import { expect, test } from "@playwright/test";
import { testUsers } from "../fixtures/test-data";

test.describe("Authentication Flow", () => {
	test("should login with valid credentials", async ({ page }) => {
		// Navigate to app - shows sign-in form directly
		await page.goto("/");

		// Wait for sign-in form to be visible (it's a div, not a heading)
		await expect(page.getByText("Sign In", { exact: true })).toBeVisible();

		// In dev mode, only email is required (automatic login)
		await page.fill(
			'input[type="email"], input[placeholder*="email"]',
			testUsers.admin.email,
		);
		await page.getByRole("button", { name: "Sign in" }).click();

		// Should redirect to dashboard or main app - wait for nav to appear
		await expect(page.locator("nav")).toBeVisible({ timeout: 15000 });
	});

	test("should show sign-in form on homepage", async ({ page }) => {
		await page.goto("/");

		// Should see sign-in form
		await expect(page.getByText("Sign In", { exact: true })).toBeVisible();
		await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
	});
});
