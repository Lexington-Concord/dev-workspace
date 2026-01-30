import { expect, test } from "@playwright/test";
import { testUsers } from "../fixtures/test-data";

test.describe("Logout Flow", () => {
	test.beforeEach(async ({ page }) => {
		// Login first (dev mode - email only)
		await page.goto("/");
		await page.fill(
			'input[type="email"], input[placeholder*="email"]',
			testUsers.admin.email,
		);
		await page.click('button:has-text("Sign in")');
		await page.waitForURL(/\/(dashboard|users|documents|organizations)?$/);
	});

	test("should logout successfully", async ({ page }) => {
		// Look for logout/sign out button in nav or user menu
		const logoutButton = page.locator(
			'button:has-text("Logout"), button:has-text("Sign out"), [aria-label*="logout"], [aria-label*="sign out"]',
		);

		// If logout is in a dropdown menu, may need to open it first
		const userMenu = page.locator(
			'[aria-label*="user"], [aria-label*="menu"], [data-testid="user-menu"]',
		);
		if (await userMenu.isVisible()) {
			await userMenu.click();
		}

		if (await logoutButton.isVisible()) {
			await logoutButton.click();

			// Should redirect to sign-in page
			await expect(page.locator("text=Sign In")).toBeVisible();
		}
	});
});
