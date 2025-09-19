// tests/ui/e2e.spec.ts
import { test, expect } from '@playwright/test';

const BASE = process.env.BASE_URL || 'http://localhost:8088';

test.describe('LivingKB UI E2E', () => {
  test('Home loads & API health is OK', async ({ page }) => {
    await page.goto(BASE, { waitUntil: 'domcontentloaded' });
    const badge = page.locator('#h_api');
    await expect(badge).toBeVisible();
    await expect(badge).toHaveText(/ok|down/i, { timeout: 15000 });
    // With stack up, health should be ok:
    const txt = await badge.textContent();
    expect(txt?.toLowerCase()).toBe('ok');
  });

  test('Ingest → visible JSON; Ask Assistant → markdown returned', async ({ page }) => {
    await page.goto(BASE);
    await page.fill('#i_title', 'E2E — Test Doc');
    await page.fill('#i_body', 'Body for E2E test doc.');
    await page.fill('#i_product', 'Identity');
    await page.fill('#i_component', 'SSO');
    await page.click('button:has-text("Ingest")');
    await expect(page.locator('#i_out')).toContainText('"title": "E2E — Test Doc"', { timeout: 10000 });

    await page.fill('#q_subject', 'SAML loop with Okta');
    await page.fill('#q_desc', 'NameID mismatch suspected');
    await page.fill('#q_product', 'Identity');
    await page.fill('#q_component', 'SSO');
    await page.click('button:has-text("Get Recommendation")');
    await expect(page.locator('#q_out')).toContainText(/Summary|Draft recommendation/i, { timeout: 15000 });
  });

  test('Radar and Drafts render', async ({ page }) => {
    await page.goto(BASE);
    await page.click('button:has-text("Refresh")'); // Knowledge Gap Radar
    await expect(page.locator('#radar_gaps')).toBeVisible();
    await expect(page.locator('#radar_stale')).toBeVisible();

    await page.click('button:has-text("Refresh")'); // Drafts Inbox refresh
    await expect(page.locator('#drafts_list')).toBeVisible();
  });

  test('Transcripts form → Covered path (no RunPod required)', async ({ page }) => {
    await page.goto(BASE);
    const payload = `[{"title":"TLS alert loop","body":"Handshake alerts after cert rotation","product":"Identity","component":"SSO"}]`;
    await page.fill('#tx_json', payload);
    await page.click('button:has-text("Detect Gaps & Draft")');
    await expect(page.locator('#tx_out')).toContainText('"status": "covered"', { timeout: 15000 });
  });
});

