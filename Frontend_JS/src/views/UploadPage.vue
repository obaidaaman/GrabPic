<script setup>
import { ref, computed } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { useSpacesStore } from '@/stores/spaces';
import { apiService } from '@/services/api';
import axios from 'axios';
import { useAuthStore } from '@/stores/auth';

const route = useRoute();
const router = useRouter();
const spacesStore = useSpacesStore();
const authStore = useAuthStore();

const spaceId = route.params.id;
const currentSpace = computed(() => spacesStore.spaces.find(s => s.id === spaceId));

const fileInput = ref(null);
const selectedFiles = ref([]);
const isUploading = ref(false);
const uploadProgress = ref(0); // 0-100
const statusMessage = ref('');
const jobId = ref(null);
const jobStatus = ref('');
let pollingInterval = null;

const handleFileSelect = (e) => {
  const files = Array.from(e.target.files);
  selectedFiles.value = [...selectedFiles.value, ...files];
};

const removeFile = (index) => {
  selectedFiles.value.splice(index, 1);
};

const formatSize = (bytes) => {
  if (bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
};

const pollJobStatus = async () => {
  if (!jobId.value) return;
  try {
    const res = await apiService.files.getJobStatus(jobId.value);
    jobStatus.value = res.status;
    
    if (res.status === 'completed') {
      clearInterval(pollingInterval);
      statusMessage.value = 'Processing complete! Faces indexed successfully.';
      setTimeout(() => {
        router.push(`/space/${spaceId}`);
      }, 2000);
    } else if (res.status === 'failed') {
      clearInterval(pollingInterval);
      statusMessage.value = 'Error: Face processing failed.';
      isUploading.value = false;
    }
  } catch (e) {
    console.error("Polling error", e);
  }
};

const startUpload = async () => {
  if (selectedFiles.value.length === 0) return;
  isUploading.value = true;
  uploadProgress.value = 5;
  statusMessage.value = 'Requesting presigned URLs...';

  try {
    // 1. Get Presigned URLs
    const fileNames = selectedFiles.value.map(f => f.name);
    const { urls } = await apiService.files.getPresignedUrls(fileNames, spaceId);
    
    uploadProgress.value = 20;
    statusMessage.value = 'Uploading to cloud storage...';

    // 2. Upload to GCS using presigned URLs
    const uploadPromises = urls.map((urlObj, index) => {
      const file = selectedFiles.value[index];
      return axios.put(urlObj.signed_url, file, {
        headers: { 'Content-Type': file.type || 'application/octet-stream' }
      });
    });

    await Promise.all(uploadPromises);
    
    uploadProgress.value = 60;
    statusMessage.value = 'Queueing face processing job...';

    // 3. Trigger face embedding processing
    const storagePaths = urls.map(u => u.storage_path);
    const uploadRes = await apiService.files.uploadFiles(
      storagePaths, 
      spaceId, 
      authStore.user?.email || 'admin@example.com'
    );
    
    uploadProgress.value = 80;
    jobId.value = Array.isArray(uploadRes.job_id) ? uploadRes.job_id[0] : uploadRes.job_id;
    statusMessage.value = 'Processing images (extracting faces)...';

    // 4. Poll for job completion
    if (jobId.value) {
      pollingInterval = setInterval(pollJobStatus, 2000);
    } else {
      // Fallback if no job id returned
      statusMessage.value = 'Upload complete.';
      uploadProgress.value = 100;
      setTimeout(() => { router.push(`/space/${spaceId}`); }, 1500);
    }

  } catch (error) {
    console.error("Upload process failed", error);
    statusMessage.value = 'Upload failed. Please try again.';
    isUploading.value = false;
  }
};
</script>

<template>
  <div class="upload-page container animate-fade-in">
    <div class="page-header mb-xl">
      <router-link :to="`/space/${spaceId}`" class="back-link">&larr; Back to Space</router-link>
      <h2 class="mt-sm">Upload Event Photos</h2>
      <p class="text-secondary mt-xs" v-if="currentSpace">Adding to: <strong>{{ currentSpace.name }}</strong></p>
    </div>

    <div class="upload-container glass-card">
      <div 
        class="dropzone" 
        @dragover.prevent 
        @drop.prevent="handleFileSelect"
        @click="!isUploading && $refs.fileInput.click()"
        :class="{ 'disabled': isUploading }"
      >
        <div class="drop-content text-center">
          <div class="text-4xl mb-md">📤</div>
          <h3>Drag & Drop Photos Here</h3>
          <p class="text-secondary mt-sm">or click to browse files (JPG, PNG)</p>
        </div>
        <input 
          ref="fileInput" 
          type="file" 
          multiple 
          accept="image/*" 
          hidden 
          @change="handleFileSelect"
          :disabled="isUploading"
        >
      </div>

      <div v-if="selectedFiles.length > 0" class="selected-files mt-lg">
        <div class="flex justify-between items-center mb-md">
          <h4>Selected Files ({{ selectedFiles.length }})</h4>
          <button v-if="!isUploading" @click="selectedFiles = []" class="btn btn-ghost btn-sm">Clear All</button>
        </div>
        
        <div class="file-list">
          <div v-for="(file, index) in selectedFiles" :key="index" class="file-item">
            <div class="file-info">
              <span class="file-icon">🖼️</span>
              <span class="file-name">{{ file.name }}</span>
              <span class="file-size text-tertiary">({{ formatSize(file.size) }})</span>
            </div>
            <button v-if="!isUploading" @click="removeFile(index)" class="remove-btn">&times;</button>
          </div>
        </div>

        <div v-if="isUploading" class="upload-progress-container mt-lg">
          <div class="flex justify-between text-sm mb-xs">
            <span class="text-accent font-semibold">{{ statusMessage }}</span>
            <span>{{ uploadProgress }}%</span>
          </div>
          <div class="progress-bar-bg">
            <div class="progress-bar-fill" :style="{ width: uploadProgress + '%' }"></div>
          </div>
          <div v-if="jobStatus" class="mt-sm text-sm text-secondary">
            Worker Status: <span class="badge badge-cyan">{{ jobStatus }}</span>
          </div>
        </div>

        <div class="mt-xl flex justify-end">
          <button 
            class="btn btn-primary btn-lg w-full" 
            @click="startUpload" 
            :disabled="isUploading"
          >
            <span v-if="!isUploading">Upload & Process {{ selectedFiles.length }} Photos</span>
            <span v-else class="flex items-center gap-sm">
              <span class="spinner" style="width: 16px; height: 16px; border-width: 2px;"></span>
              Processing...
            </span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.upload-page {
  padding-top: var(--space-xl);
  padding-bottom: var(--space-4xl);
  max-width: 800px;
}

.back-link {
  font-size: 0.9rem;
  font-weight: 500;
  color: var(--text-tertiary);
}
.back-link:hover {
  color: var(--text-primary);
}

.upload-container {
  padding: var(--space-xl);
}

.dropzone {
  border: 2px dashed var(--glass-border-hover);
  border-radius: var(--radius-lg);
  padding: var(--space-4xl) var(--space-xl);
  cursor: pointer;
  transition: all var(--duration-fast);
  background: rgba(0,0,0,0.2);
}

.dropzone:hover:not(.disabled) {
  background: rgba(139, 92, 246, 0.05);
  border-color: var(--color-accent-violet);
}

.dropzone.disabled {
  cursor: not-allowed;
  opacity: 0.7;
}

.text-4xl { font-size: 3rem; }

.file-list {
  max-height: 250px;
  overflow-y: auto;
  border: 1px solid var(--glass-border);
  border-radius: var(--radius-md);
  background: rgba(0,0,0,0.2);
}

.file-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: var(--space-sm) var(--space-md);
  border-bottom: 1px solid var(--glass-border);
}
.file-item:last-child {
  border-bottom: none;
}

.file-info {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  overflow: hidden;
}

.file-name {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 300px;
}

.remove-btn {
  background: transparent;
  border: none;
  color: var(--text-secondary);
  font-size: 1.25rem;
  cursor: pointer;
}
.remove-btn:hover {
  color: var(--color-accent-rose);
}

/* Progress bar */
.progress-bar-bg {
  width: 100%;
  height: 8px;
  background: var(--color-bg-tertiary);
  border-radius: var(--radius-full);
  overflow: hidden;
}

.progress-bar-fill {
  height: 100%;
  background: var(--gradient-primary);
  transition: width 0.3s ease;
}
</style>
