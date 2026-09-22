<script setup>
import { ref, onMounted, onUnmounted } from 'vue';
import { useRouter } from 'vue-router';
import { useAuthStore } from '@/stores/auth';

const router = useRouter();
const authStore = useAuthStore();

const videoRef = ref(null);
const canvasRef = ref(null);
const stream = ref(null);
const isCapturing = ref(false);
const error = ref('');
const streamActive = ref(false);

const startCamera = async () => {
  error.value = '';
  try {
    stream.value = await navigator.mediaDevices.getUserMedia({ 
      video: { facingMode: 'user' } 
    });
    if (videoRef.value) {
      videoRef.value.srcObject = stream.value;
      streamActive.value = true;
    }
  } catch (err) {
    console.error("Camera error:", err);
    error.value = "Failed to access camera. Please allow permissions or use file upload.";
  }
};

const stopCamera = () => {
  if (stream.value) {
    stream.value.getTracks().forEach(track => track.stop());
    streamActive.value = false;
  }
};

onMounted(() => {
  startCamera();
});

onUnmounted(() => {
  stopCamera();
});

const handleLogin = async (file) => {
  isCapturing.value = true;
  error.value = '';
  try {
    await authStore.loginWithFace(file);
    router.push('/dashboard');
  } catch (err) {
    error.value = err.response?.data?.detail || err.response?.data?.message || 'Authentication failed. Please try again.';
    isCapturing.value = false;
    startCamera(); // Restart camera if failed
  }
};

const captureAndLogin = () => {
  if (!videoRef.value || !canvasRef.value) return;
  
  const video = videoRef.value;
  const canvas = canvasRef.value;
  const ctx = canvas.getContext('2d');
  
  // Set canvas dimensions to match video
  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  
  // Draw current frame
  ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
  
  // Convert to Blob
  canvas.toBlob((blob) => {
    if (blob) {
      stopCamera();
      const file = new File([blob], "selfie.jpg", { type: "image/jpeg" });
      handleLogin(file);
    }
  }, 'image/jpeg', 0.9);
};

const handleFileUpload = (e) => {
  const file = e.target.files[0];
  if (file) {
    stopCamera();
    handleLogin(file);
  }
};
</script>

<template>
  <div class="login-page container">
    <div class="login-container glass-card animate-fade-in-up">
      <div class="text-center mb-lg">
        <h2>Face Authentication</h2>
        <p class="text-secondary mt-sm">Look at the camera to sign in or create an account</p>
      </div>

      <div v-if="error" class="alert alert-error mb-md">
        ⚠️ {{ error }}
      </div>

      <div class="camera-container" :class="{ 'is-capturing': isCapturing }">
        <video 
          ref="videoRef" 
          autoplay 
          playsinline 
          muted 
          class="camera-feed"
          v-show="streamActive && !isCapturing"
        ></video>
        
        <div v-if="isCapturing" class="processing-overlay">
          <div class="spinner"></div>
          <p class="mt-md">Analyzing facial embedding...</p>
        </div>

        <div v-if="streamActive && !isCapturing" class="scan-guide">
          <div class="corner top-left"></div>
          <div class="corner top-right"></div>
          <div class="corner bottom-left"></div>
          <div class="corner bottom-right"></div>
        </div>
      </div>

      <canvas ref="canvasRef" style="display: none;"></canvas>

      <div class="actions mt-lg">
        <button 
          class="btn btn-primary w-full btn-lg" 
          @click="captureAndLogin" 
          :disabled="!streamActive || isCapturing"
        >
          {{ isCapturing ? 'Processing...' : 'Capture & Login' }}
        </button>
        
        <div class="divider">
          <span>OR</span>
        </div>

        <div class="upload-fallback text-center">
          <label class="btn btn-secondary w-full">
            Upload Photo
            <input type="file" accept="image/*" @change="handleFileUpload" hidden :disabled="isCapturing">
          </label>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.login-page {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: calc(100vh - 80px);
  padding: var(--space-xl) var(--space-md);
}

.login-container {
  width: 100%;
  max-width: 480px;
  padding: var(--space-2xl);
  display: flex;
  flex-direction: column;
}

.camera-container {
  position: relative;
  width: 100%;
  aspect-ratio: 4/3;
  background: var(--color-bg-primary);
  border-radius: var(--radius-lg);
  overflow: hidden;
  border: 1px solid var(--glass-border);
}

.camera-container.is-capturing {
  border-color: var(--color-accent-violet);
  box-shadow: 0 0 20px rgba(139, 92, 246, 0.3);
}

.camera-feed {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transform: scaleX(-1); /* Mirror effect */
}

.processing-overlay {
  position: absolute;
  inset: 0;
  background: rgba(10, 14, 26, 0.9);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: var(--color-accent-cyan);
}

.scan-guide {
  position: absolute;
  inset: 15%;
  pointer-events: none;
}

.corner {
  position: absolute;
  width: 30px;
  height: 30px;
  border-color: var(--color-accent-violet);
  border-style: solid;
  transition: all 0.3s ease;
}

.top-left { top: 0; left: 0; border-width: 3px 0 0 3px; border-top-left-radius: 12px; }
.top-right { top: 0; right: 0; border-width: 3px 3px 0 0; border-top-right-radius: 12px; }
.bottom-left { bottom: 0; left: 0; border-width: 0 0 3px 3px; border-bottom-left-radius: 12px; }
.bottom-right { bottom: 0; right: 0; border-width: 0 3px 3px 0; border-bottom-right-radius: 12px; }

.camera-container:hover .corner {
  border-color: var(--color-accent-cyan);
}

.divider {
  display: flex;
  align-items: center;
  text-align: center;
  margin: var(--space-lg) 0;
}
.divider::before,
.divider::after {
  content: '';
  flex: 1;
  border-bottom: 1px solid var(--glass-border);
}
.divider span {
  padding: 0 var(--space-md);
  color: var(--text-tertiary);
  font-size: 0.85rem;
  font-weight: 600;
}
</style>
