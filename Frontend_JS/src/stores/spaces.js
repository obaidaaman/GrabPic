import { defineStore } from 'pinia';
import { ref } from 'vue';
import { apiService } from '@/services/api';

export const useSpacesStore = defineStore('spaces', () => {
  const spaces = ref([]);
  const currentSpace = ref(null);
  const images = ref([]);
  const loading = ref(false);
  const error = ref(null);

  const fetchSpaces = async () => {
    loading.value = true;
    error.value = null;
    try {
      spaces.value = await apiService.spaces.getAll();
    } catch (err) {
      error.value = err.response?.data?.detail || 'Failed to fetch spaces';
      throw err;
    } finally {
      loading.value = false;
    }
  };

  const createSpace = async (name, password) => {
    loading.value = true;
    error.value = null;
    try {
      const newSpace = await apiService.spaces.create(name, password);
      spaces.value.push(newSpace);
      return newSpace;
    } catch (err) {
      error.value = err.response?.data?.detail || 'Failed to create space';
      throw err;
    } finally {
      loading.value = false;
    }
  };

  const joinSpace = async (name, password) => {
    loading.value = true;
    error.value = null;
    try {
      const space = await apiService.spaces.join(name, password);
      // Fetch spaces again to make sure we have the updated list
      await fetchSpaces();
      return space;
    } catch (err) {
      error.value = err.response?.data?.detail || 'Failed to join space';
      throw err;
    } finally {
      loading.value = false;
    }
  };

  const fetchImages = async (spaceId) => {
    loading.value = true;
    error.value = null;
    try {
      images.value = await apiService.spaces.getImages(spaceId);
    } catch (err) {
      error.value = err.response?.data?.detail || 'Failed to fetch images';
      throw err;
    } finally {
      loading.value = false;
    }
  };

  const setCurrentSpace = (space) => {
    currentSpace.value = space;
  };

  return {
    spaces,
    currentSpace,
    images,
    loading,
    error,
    fetchSpaces,
    createSpace,
    joinSpace,
    fetchImages,
    setCurrentSpace,
  };
});
