// Cypress config for the auth-api-test mock auth service.
// Repo path: cypress.config.js
//
// baseUrl is the mock service. Override with CYPRESS_BASE_URL when needed:
//   CYPRESS_BASE_URL=http://127.0.0.1:8000 npx cypress run
// Video recording is off to keep CI runs light.

const { defineConfig } = require('cypress');

module.exports = defineConfig({
  e2e: {
    baseUrl: 'http://127.0.0.1:8000',
    video: false,
    supportFile: false,
  },
});
