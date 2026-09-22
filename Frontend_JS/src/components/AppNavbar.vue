<script setup>
import { useAuthStore } from '@/stores/auth';
import { computed } from 'vue';
import { useRouter } from 'vue-router';

const authStore = useAuthStore();
const router = useRouter();

const isAuthenticated = computed(() => !!authStore.token);

const handleLogout = async () => {
  await authStore.logout();
  router.push('/');
};
</script>

<template>
  <nav class="navbar glass-card">
    <div class="container navbar-container">
      <router-link to="/" class="logo">
        <span class="logo-icon">📸</span>
        <span class="logo-text">GrabPic</span>
      </router-link>

      <div class="nav-links">
        <template v-if="isAuthenticated">
          <router-link to="/dashboard" class="nav-link">Dashboard</router-link>
          <button @click="handleLogout" class="btn btn-ghost btn-sm">Logout</button>
        </template>
        <template v-else>
          <router-link to="/login" class="btn btn-primary btn-sm">Login / Signup</router-link>
        </template>
      </div>
    </div>
  </nav>
</template>

<style scoped>
.navbar {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  z-index: 50;
  border-radius: 0;
  border-top: none;
  border-left: none;
  border-right: none;
  padding: var(--space-md) 0;
}

.navbar-container {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.logo {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
}

.logo-icon {
  font-size: 1.5rem;
}

.logo-text {
  font-family: var(--font-heading);
  font-size: 1.25rem;
  font-weight: 700;
  background: var(--gradient-primary);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.nav-links {
  display: flex;
  align-items: center;
  gap: var(--space-md);
}

.nav-link {
  color: var(--text-primary);
  font-weight: 500;
  transition: color var(--duration-fast);
}

.nav-link:hover,
.nav-link.router-link-active {
  color: var(--color-accent-violet);
}
</style>
