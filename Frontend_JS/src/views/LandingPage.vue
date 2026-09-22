<script setup>
</script>

<template>
  <div class="landing-page">
    <section class="hero container">
      <div class="hero-content stagger">
        <h1 class="animate-fade-in-up">
          Find Yourself in the <br>
          <span class="gradient-text">Event Haystack</span>
        </h1>
        <p class="hero-subtitle animate-fade-in-up">
          Upload a selfie and our AI instantly discovers every photo of you from any event. Fast, private, and secure.
        </p>
        <div class="hero-actions animate-fade-in-up">
          <router-link to="/login" class="btn btn-primary btn-lg">Get Started</router-link>
          <a href="#features" class="btn btn-secondary btn-lg">Learn More</a>
        </div>
      </div>
      <div class="hero-visual animate-fade-in">
        <div class="glass-card hero-mockup">
          <div class="mockup-header">
            <span class="dot red"></span>
            <span class="dot yellow"></span>
            <span class="dot green"></span>
          </div>
          <div class="mockup-body">
            <div class="scan-animation">
              <div class="scan-line"></div>
              <div class="face-placeholder">👤</div>
            </div>
            <div class="match-results">
              <div class="match-thumb shimmer-loading"></div>
              <div class="match-thumb shimmer-loading" style="animation-delay: 200ms"></div>
              <div class="match-thumb shimmer-loading" style="animation-delay: 400ms"></div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section id="features" class="features container">
      <div class="text-center mb-lg">
        <h2 class="gradient-text">Why GrabPic?</h2>
      </div>
      <div class="grid grid-3">
        <div class="feature-card glass-card">
          <div class="feature-icon">🚀</div>
          <h3>Lightning Fast</h3>
          <p>Powered by Qdrant vector search for sub-second retrieval from thousands of images.</p>
        </div>
        <div class="feature-card glass-card">
          <div class="feature-icon">🔒</div>
          <h3>Privacy First</h3>
          <p>No public identities or manual tagging. Only you can find your photos using a live selfie.</p>
        </div>
        <div class="feature-card glass-card">
          <div class="feature-icon">📂</div>
          <h3>Event Spaces</h3>
          <p>Isolated namespaces for weddings, conferences, and meetups ensuring secure boundaries.</p>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.landing-page {
  padding-bottom: var(--space-4xl);
}

.hero {
  min-height: calc(100vh - 80px);
  display: grid;
  grid-template-columns: 1fr 1fr;
  align-items: center;
  gap: var(--space-4xl);
}

@media (max-width: 900px) {
  .hero {
    grid-template-columns: 1fr;
    text-align: center;
    padding-top: var(--space-2xl);
  }
  .hero-actions {
    justify-content: center;
  }
}

.hero-subtitle {
  font-size: 1.1rem;
  color: var(--text-secondary);
  margin: var(--space-lg) 0;
  max-width: 500px;
}

@media (max-width: 900px) {
  .hero-subtitle {
    margin-left: auto;
    margin-right: auto;
  }
}

.hero-actions {
  display: flex;
  gap: var(--space-md);
  margin-top: var(--space-xl);
}

/* Mockup */
.hero-mockup {
  width: 100%;
  max-width: 400px;
  margin: 0 auto;
  background: rgba(17, 24, 39, 0.6);
  border: 1px solid var(--glass-border-hover);
  position: relative;
  overflow: hidden;
}

.hero-mockup::before {
  content: '';
  position: absolute;
  top: -50px;
  right: -50px;
  width: 150px;
  height: 150px;
  background: var(--color-accent-violet);
  filter: blur(80px);
  opacity: 0.5;
  z-index: 0;
}

.mockup-header {
  padding: var(--space-sm) var(--space-md);
  border-bottom: 1px solid var(--glass-border);
  display: flex;
  gap: 6px;
  position: relative;
  z-index: 1;
}

.dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
}
.dot.red { background: #ef4444; }
.dot.yellow { background: #eab308; }
.dot.green { background: #22c55e; }

.mockup-body {
  padding: var(--space-xl);
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-xl);
}

.scan-animation {
  width: 120px;
  height: 120px;
  border: 2px dashed var(--color-accent-cyan);
  border-radius: var(--radius-md);
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 4rem;
  overflow: hidden;
}

.scan-line {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 3px;
  background: var(--color-accent-violet);
  box-shadow: 0 0 10px var(--color-accent-violet);
  animation: scanLine 2s linear infinite;
}

.match-results {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: var(--space-sm);
  width: 100%;
}

.match-thumb {
  aspect-ratio: 1;
  border-radius: var(--radius-sm);
  background: var(--color-bg-tertiary);
}

.shimmer-loading {
  background: linear-gradient(90deg, var(--color-bg-tertiary) 0%, rgba(255,255,255,0.05) 50%, var(--color-bg-tertiary) 100%);
  background-size: 200% 100%;
  animation: shimmer 2s infinite linear;
}

/* Features */
.features {
  margin-top: var(--space-4xl);
}

.feature-card {
  padding: var(--space-xl);
  text-align: center;
}

.feature-icon {
  font-size: 3rem;
  margin-bottom: var(--space-md);
}

.feature-card p {
  color: var(--text-secondary);
  font-size: 0.95rem;
  margin-top: var(--space-sm);
}
</style>
