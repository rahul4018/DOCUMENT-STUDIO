import { expect, test } from "@playwright/test";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const email = `e2e_${Date.now()}@example.com`;
const password = "Str0ng-Passw0rd!";
const username = `u${Date.now().toString().slice(-8)}`;
const pdfPassword = "Lock1!";

/** Minimal valid 1-page PDF */
function writeMiniPdf(filePath: string, label: string) {
  const content = `%PDF-1.4
1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj
2 0 obj<< /Type /Pages /Kids [3 0 R] /Count 1 >>endobj
3 0 obj<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 200] /Contents 4 0 R /Resources<< /Font<< /F1 5 0 R >> >> >>endobj
4 0 obj<< /Length 44 >>stream
BT /F1 12 Tf 40 100 Td (${label}) Tj ET
endstream
endobj
5 0 obj<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>endobj
xref
0 6
0000000000 65535 f 
0000000009 00000 n 
0000000058 00000 n 
0000000115 00000 n 
0000000266 00000 n 
0000000361 00000 n 
trailer<< /Size 6 /Root 1 0 R >>
startxref
434
%%EOF
`;
  fs.writeFileSync(filePath, content, "utf8");
}

test.describe("DOCUMENT STUDIO smoke", () => {
  test("register, merge, protect, and unlock a PDF", async ({ page }) => {
    test.setTimeout(180_000);
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "ds-e2e-"));
    const pdfA = path.join(tmp, "a.pdf");
    const pdfB = path.join(tmp, "b.pdf");
    const protectedPath = path.join(tmp, "protected.pdf");
    writeMiniPdf(pdfA, "DocA");
    writeMiniPdf(pdfB, "DocB");

    await page.goto("/login");
    await page.getByRole("button", { name: /need an account|create/i }).click();
    await page.locator('input[type="email"]').fill(email);
    await page.locator('input[type="password"]').fill(password);
    const usernameField = page.getByLabel(/username/i);
    if (await usernameField.count()) {
      await usernameField.fill(username);
    }
    await page.getByRole("button", { name: /^register$/i }).click();
    await expect(page).toHaveURL(/\/$/);
    await expect(page.getByText(/Document tools/i)).toBeVisible();

    // Merge
    await page.goto("/tools/merge_pdf");
    await expect(page.getByRole("heading", { name: /Merge PDF/i })).toBeVisible();
    const mergeInput = page.locator('input[type="file"][multiple]');
    await expect(mergeInput).toBeVisible({ timeout: 15_000 });
    await mergeInput.setInputFiles([pdfA, pdfB]);
    await page.getByRole("button", { name: /^process$/i }).click();
    await expect(page.getByText(/job completed/i)).toBeVisible({ timeout: 90_000 });

    // Protect
    await page.goto("/tools/protect_pdf");
    await page.locator('input[type="file"]').setInputFiles(pdfA);
    await page.locator('input[type="password"]').first().fill(pdfPassword);
    await page.getByRole("button", { name: /^process$/i }).click();
    await expect(page.getByText(/job completed/i)).toBeVisible({ timeout: 90_000 });
    const protectLink = page.getByRole("link", { name: /download result/i });
    await expect(protectLink).toBeVisible();
    const href = await protectLink.getAttribute("href");
    expect(href).toBeTruthy();
    const downloadUrl = new URL(href!, page.url()).toString();
    const downloadRes = await page.request.get(downloadUrl);
    expect(
      downloadRes.ok(),
      `download ${downloadRes.status()} ${downloadUrl} ${(await downloadRes.text()).slice(0, 200)}`,
    ).toBeTruthy();
    const body = await downloadRes.body();
    fs.writeFileSync(protectedPath, body);
    expect(body.byteLength).toBeGreaterThan(64);

    // Unlock the protected output
    await page.goto("/tools/unlock_pdf");
    await expect(page.getByRole("heading", { name: /Unlock PDF/i })).toBeVisible();
    await page.locator('input[type="file"]').setInputFiles(protectedPath);
    await page.locator('input[type="password"]').first().fill(pdfPassword);
    await page.getByRole("button", { name: /^process$/i }).click();
    await expect(page.getByText(/job completed/i)).toBeVisible({ timeout: 120_000 });
  });
});
