import { expect, test } from "@playwright/test";
import { testUsers } from "../fixtures/test-data";

test.describe("User CRUD Operations", () => {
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

	test("should navigate to users page", async ({ page }) => {
		await page.goto("/users");

		// Should see users heading (wait for content, not absence of spinner)
		await expect(page.getByText("Users").first()).toBeVisible({
			timeout: 30000,
		});
	});

	test("should show users page content", async ({ page }) => {
		await page.goto("/users");

		// Wait for any users-related content to appear
		await expect(page.getByText(/users|no users/i).first()).toBeVisible({
			timeout: 30000,
		});
	});
});
