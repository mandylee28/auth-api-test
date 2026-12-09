// Minimal Cypress smoke spec for the auth-api-test mock auth service.
// Repo path: cypress/e2e/smoke.cy.js
// Same coverage as the Playwright smoke test: docs page, /health, /login, /me.
// Note: Swagger UI's JS does not render in headless CI, so the docs check
// only asserts the page title and the mount point, not the rendered text.

describe('auth-api-test smoke', () => {
  it('serves the API docs page', () => {
    cy.visit('/docs');
    cy.title().should('contain', 'Mock Auth Service');
    cy.get('#swagger-ui').should('exist');
  });

  it('health check returns ok', () => {
    cy.request('/health').its('body').should('deep.equal', { status: 'ok' });
  });

  it('login returns a bearer token and /me works', () => {
    cy.request('POST', '/login', {
      email: 'alice@example.com',
      password: 'Passw0rd!',
    }).then((login) => {
      expect(login.status).to.eq(200);
      expect(login.body).to.have.property('access_token');
      expect(login.body.token_type).to.eq('bearer');

      cy.request({
        url: '/me',
        headers: { Authorization: `Bearer ${login.body.access_token}` },
      }).then((me) => {
        expect(me.status).to.eq(200);
        expect(me.body.email).to.eq('alice@example.com');
      });
    });
  });
});
