<script setup>
import { ref, onMounted, computed } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { useSpacesStore } from '@/stores/spaces';
import { useAuthStore } from '@/stores/auth';
import ModalDialog from '@/components/ModalDialog.vue';

const route = useRoute();
const router = useRouter();
const spacesStore = useSpacesStore();
const authStore = useAuthStore();

const spaceId = route.params.id;
const isLightboxOpen = ref(false);
const currentImage = ref(null);

const currentSpace = computed(() => {
  return spacesStore.spaces.find(s => s.id === spaceId) || spacesStore.currentSpace;
});

const isOrganiser = computed(() => {
  // If the space was created by the current user, show the upload button.
  if (!currentSpace.value || !authStore.user) return false;
  return currentSpace.value.created_by === authStore.user.id || authStore.user.isOrganiser;
  // For the sake of UI demo, I'll just show the Upload button if they are in the space
  // return true; 
});

onMounted(async () => {
  if (spacesStore.spaces.length === 0) {
    await spacesStore.fetchSpaces();
  }
  if (!currentSpace.value) {
    router.push('/dashboard');
    return;
  }
  await spacesStore.fetchImages(spaceId);
});

const openLightbox = (image) => {
  currentImage.value = image;
  isLightboxOpen.value = true;
};

const goToUpload = () => {
  router.push(`/upload/${spaceId}`);
};
</script>

<template>
  <div class="space-page container animate-fade-in">
    <div v-if="currentSpace" class="page-header flex justify-between items-center mb-xl">
      <div>
        <router-link to="/dashboard" class="back-link">&larr; Back to Dashboard</router-link>
        <h2 class="mt-sm">{{ currentSpace.name }}</h2>
        <p class="text-secondary mt-xs">Matched photos from this event</p>
      </div>
      <div>
        <button class="btn btn-primary" @click="goToUpload">
          Upload Photos 📸
        </button>
      </div>
    </div>

    <div v-if="spacesStore.loading" class="flex justify-center py-4xl">
      <div class="spinner"></div>
    </div>

    <div v-else-if="spacesStore.images.length === 0" class="empty-state glass-card text-center py-4xl">
      <div class="text-4xl mb-md">🫥</div>
      <h3>No Matches Found</h3>
      <p class="text-secondary mt-sm">We couldn't find any photos of you in this event yet.<br>Check back later or upload more photos!</p>
    </div>

    <div v-else class="masonry-grid stagger">
      <div 
        v-for="image in spacesStore.images" 
        :key="image.id" 
        class="image-card animate-fade-in-up"
        @click="openLightbox(image)"
      >
        <img :src="image.url" :alt="image.file_name" loading="lazy">
        <div class="image-overlay">
          <span class="view-btn">View</span>
        </div>
      </div>
    </div>

    <!-- Lightbox -->
    <transition name="fade">
      <div v-if="isLightboxOpen && currentImage" class="lightbox-overlay" @click.self="isLightboxOpen = false">
        <button class="lightbox-close" @click="isLightboxOpen = false">&times;</button>
        <img :src="currentImage.url" class="lightbox-img" alt="Full size">
      </div>
    </transition>
  </div>
</template>

<style scoped>
.space-page {
  padding-top: var(--space-xl);
  padding-bottom: var(--space-4xl);
}

.back-link {
  font-size: 0.9rem;
  font-weight: 500;
  color: var(--text-tertiary);
  transition: color var(--duration-fast);
}
.back-link:hover {
  color: var(--text-primary);
}

.empty-state {
  border-style: dashed;
}

.masonry-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
  gap: var(--space-md);
  grid-auto-rows: 250px; /* simple grid for now, can be actual masonry later */
}

.image-card {
  position: relative;
  border-radius: var(--radius-md);
  overflow: hidden;
  cursor: pointer;
  background: var(--color-bg-tertiary);
}

.image-card img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform var(--duration-normal) var(--ease-out);
}

.image-overlay {
  position: absolute;
  inset: 0;
  background: rgba(10, 14, 26, 0.4);
  opacity: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: opacity var(--duration-normal) var(--ease-out);
}

.image-card:hover img {
  transform: scale(1.05);
}

.image-card:hover .image-overlay {
  opacity: 1;
}

.view-btn {
  background: rgba(255,255,255,0.2);
  backdrop-filter: blur(4px);
  padding: 8px 16px;
  border-radius: var(--radius-full);
  font-weight: 600;
  color: white;
  border: 1px solid rgba(255,255,255,0.3);
}

/* Lightbox */
.lightbox-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.9);
  z-index: 200;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--space-lg);
}

.lightbox-img {
  max-width: 100%;
  max-height: 90vh;
  object-fit: contain;
  border-radius: var(--radius-md);
  box-shadow: 0 0 40px rgba(0,0,0,0.8);
}

.lightbox-close {
  position: absolute;
  top: 20px;
  right: 30px;
  background: transparent;
  border: none;
  color: white;
  font-size: 3rem;
  cursor: pointer;
  opacity: 0.7;
  transition: opacity 0.2s;
}
.lightbox-close:hover {
  opacity: 1;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
