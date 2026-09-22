<script setup>
import { ref, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { useSpacesStore } from '@/stores/spaces';
import { useAuthStore } from '@/stores/auth';
import ModalDialog from '@/components/ModalDialog.vue';

const router = useRouter();
const spacesStore = useSpacesStore();
const authStore = useAuthStore();

const isCreateModalOpen = ref(false);
const isJoinModalOpen = ref(false);

const spaceForm = ref({ name: '', password: '' });
const formError = ref('');
const isSubmitting = ref(false);

onMounted(() => {
  spacesStore.fetchSpaces();
});

const handleCreateSpace = async () => {
  if (!spaceForm.value.name || !spaceForm.value.password) {
    formError.value = 'Name and password are required.';
    return;
  }
  isSubmitting.value = true;
  formError.value = '';
  try {
    await spacesStore.createSpace(spaceForm.value.name, spaceForm.value.password);
    isCreateModalOpen.value = false;
    spaceForm.value = { name: '', password: '' };
  } catch (err) {
    formError.value = spacesStore.error || 'Failed to create space.';
  } finally {
    isSubmitting.value = false;
  }
};

const handleJoinSpace = async () => {
  if (!spaceForm.value.name || !spaceForm.value.password) {
    formError.value = 'Name and password are required.';
    return;
  }
  isSubmitting.value = true;
  formError.value = '';
  try {
    await spacesStore.joinSpace(spaceForm.value.name, spaceForm.value.password);
    isJoinModalOpen.value = false;
    spaceForm.value = { name: '', password: '' };
  } catch (err) {
    formError.value = spacesStore.error || 'Invalid credentials or already a member.';
  } finally {
    isSubmitting.value = false;
  }
};

const openModal = (type) => {
  formError.value = '';
  spaceForm.value = { name: '', password: '' };
  if (type === 'create') isCreateModalOpen.value = true;
  else isJoinModalOpen.value = true;
};

const goToSpace = (space) => {
  spacesStore.setCurrentSpace(space);
  router.push(`/space/${space.id}`);
};

const formatDate = (dateString) => {
  if (!dateString) return '';
  return new Date(dateString).toLocaleDateString(undefined, { 
    year: 'numeric', month: 'short', day: 'numeric' 
  });
};
</script>

<template>
  <div class="dashboard container animate-fade-in">
    <div class="dashboard-header flex justify-between items-center mb-xl">
      <div>
        <h2>My Event Spaces</h2>
        <p class="text-secondary mt-sm">Welcome back. Manage your accessible events here.</p>
      </div>
      <div class="flex gap-md">
        <button class="btn btn-secondary" @click="openModal('join')">Join Space</button>
        <button class="btn btn-primary" @click="openModal('create')">Create Space</button>
      </div>
    </div>

    <div v-if="spacesStore.loading && spacesStore.spaces.length === 0" class="flex justify-center mt-4xl">
      <div class="spinner"></div>
    </div>

    <div v-else-if="spacesStore.spaces.length === 0" class="empty-state glass-card text-center py-4xl">
      <div class="text-4xl mb-md">📸</div>
      <h3>No Spaces Yet</h3>
      <p class="text-secondary mt-sm">You haven't joined or created any event spaces.</p>
      <div class="flex justify-center gap-md mt-lg">
        <button class="btn btn-primary" @click="openModal('join')">Join an Event</button>
      </div>
    </div>

    <div v-else class="grid grid-3 stagger">
      <div 
        v-for="space in spacesStore.spaces" 
        :key="space.id"
        class="space-card glass-card animate-fade-in-up"
        @click="goToSpace(space)"
      >
        <div class="space-card-content">
          <div class="space-icon">🎉</div>
          <h3>{{ space.name }}</h3>
          <p class="text-secondary text-sm mt-sm">
            Created: {{ formatDate(space.created_at) }}
          </p>
        </div>
        <div class="space-card-footer">
          <span class="text-accent text-sm font-semibold">Enter Space &rarr;</span>
        </div>
      </div>
    </div>

    <!-- Create Modal -->
    <ModalDialog 
      :isOpen="isCreateModalOpen" 
      title="Create New Space" 
      @close="isCreateModalOpen = false"
    >
      <form @submit.prevent="handleCreateSpace" class="flex-col gap-md">
        <div class="input-group">
          <label class="input-label">Space Name</label>
          <input v-model="spaceForm.name" type="text" class="input" placeholder="e.g. John's Wedding" required>
        </div>
        <div class="input-group">
          <label class="input-label">Space Password</label>
          <input v-model="spaceForm.password" type="password" class="input" placeholder="Set a strong password" required>
        </div>
        <div v-if="formError" class="alert alert-error">{{ formError }}</div>
        <div class="flex justify-end gap-sm mt-md">
          <button type="button" class="btn btn-ghost" @click="isCreateModalOpen = false">Cancel</button>
          <button type="submit" class="btn btn-primary" :disabled="isSubmitting">
            {{ isSubmitting ? 'Creating...' : 'Create' }}
          </button>
        </div>
      </form>
    </ModalDialog>

    <!-- Join Modal -->
    <ModalDialog 
      :isOpen="isJoinModalOpen" 
      title="Join Event Space" 
      @close="isJoinModalOpen = false"
    >
      <form @submit.prevent="handleJoinSpace" class="flex-col gap-md">
        <div class="input-group">
          <label class="input-label">Space Name</label>
          <input v-model="spaceForm.name" type="text" class="input" placeholder="Enter exact space name" required>
        </div>
        <div class="input-group">
          <label class="input-label">Access Password</label>
          <input v-model="spaceForm.password" type="password" class="input" placeholder="Enter space password" required>
        </div>
        <div v-if="formError" class="alert alert-error">{{ formError }}</div>
        <div class="flex justify-end gap-sm mt-md">
          <button type="button" class="btn btn-ghost" @click="isJoinModalOpen = false">Cancel</button>
          <button type="submit" class="btn btn-primary" :disabled="isSubmitting">
            {{ isSubmitting ? 'Joining...' : 'Join' }}
          </button>
        </div>
      </form>
    </ModalDialog>
  </div>
</template>

<style scoped>
.dashboard {
  padding-top: var(--space-xl);
  padding-bottom: var(--space-4xl);
}

@media (max-width: 640px) {
  .dashboard-header {
    flex-direction: column;
    align-items: flex-start;
    gap: var(--space-md);
  }
}

.empty-state {
  padding: 4rem 2rem;
  border-style: dashed;
}

.text-4xl {
  font-size: 3rem;
}

.space-card {
  cursor: pointer;
  display: flex;
  flex-direction: column;
  height: 100%;
}

.space-card-content {
  padding: var(--space-lg);
  flex: 1;
}

.space-icon {
  font-size: 2rem;
  margin-bottom: var(--space-md);
  width: 50px;
  height: 50px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255,255,255,0.05);
  border-radius: var(--radius-md);
}

.space-card-footer {
  padding: var(--space-md) var(--space-lg);
  border-top: 1px solid var(--glass-border);
  background: rgba(0,0,0,0.1);
  transition: background var(--duration-fast);
}

.space-card:hover .space-card-footer {
  background: rgba(139, 92, 246, 0.1);
}

.text-sm {
  font-size: 0.85rem;
}
.font-semibold {
  font-weight: 600;
}
</style>
