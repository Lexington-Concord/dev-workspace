import { expect, test } from "@playwright/test";
import { testUsers } from "../fixtures/test-data";

test.describe("Organization CRUD Operations", () => {
	test.beforeEach(async ({ page }) => {
		// Login (dev mode - email only)
		await page.goto("/");
		await page.fill(
			'input[type="email"], input[placeholder*="email"]',
			testUsers.admin.email,
		);
		await page.getByRole("button", { name: "Sign in" }).click();
		await expect(page.locator("nav")).toBeVisible({ timeout: 15000 });
	});

	test("should navigate to organizations page", async ({ page }) => {
		await page.goto("/organizations");

		// Should see organizations heading
		await expect(page.getByText(/organization/i).first()).toBeVisible({
			timeout: 30000,
		});
	});

	test("should show organizations page content", async ({ page }) => {
		await page.goto("/organizations");

		// Wait for any org-related content to appear
		await expect(
			page.getByText(/organization|no organization/i).first(),
		).toBeVisible({ timeout: 30000 });
	});
});
