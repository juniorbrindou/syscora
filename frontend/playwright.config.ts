import { defineConfig, devices } from '@playwright/test';

const API_PORT = 8501;
const WEB_PORT = 8502;

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  workers: 1,
  reporter: process.env.CI ? 'github' : 'list',
  timeout: 60_000,
  use: {
    baseURL: `http://127.0.0.1:${WEB_PORT}`,
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
  ],
  webServer: [
    {
      command: `python -m uvicorn main:app --host 127.0.0.1 --port ${API_PORT}`,
      cwd: '../backend',
      url: `http://127.0.0.1:${API_PORT}/health`,
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
      env: {
        ...process.env,
        ENV: 'development',
        SECRET_KEY: 'e2e-test-secret-key',
        ADMIN_INITIAL_PASSWORD: 'Admin@2024',
        DATABASE_URL: 'sqlite:///./e2e_playwright.db',
        CORS_ORIGINS: `http://127.0.0.1:${WEB_PORT}`,
        SEED_DEMO_DATA: 'true',
      },
    },
    {
      command: `npx ng serve --port ${WEB_PORT} --host 127.0.0.1`,
      url: `http://127.0.0.1:${WEB_PORT}`,
      reuseExistingServer: !process.env.CI,
      timeout: 180_000,
    },
  ],
});
