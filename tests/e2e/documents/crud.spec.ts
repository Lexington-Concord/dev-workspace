import { expect, test } from "@playwright/test";
import { testUsers } from "../fixtures/test-data";

test.describe("Document CRUD Operations", () => {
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

	test("should navigate to documents page", async ({ page }) => {
		await page.goto("/documents");

		// Should see documents heading
		await expect(page.getByText(/document/i).first()).toBeVisible({
			timeout: 30000,
		});
	});

	test("should show documents page content", async ({ page }) => {
		await page.goto("/documents");

		// Wait for any doc-related content to appear
		await expect(page.getByText(/document|no document/i).first()).toBeVisible({
			timeout: 30000,
		});
	});
});
