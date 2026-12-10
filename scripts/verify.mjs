// 삼신 동작 검증: 헤드리스 크롬으로 index.html을 열어 입력 → 풀이 → PDF까지 확인
//   처음 한 번: npm run verify:install   (크롬 내려받기)
//   이후:       npm run verify            (기본 index.html)
//               npm run verify -- https://chaewooda-art.github.io/samsin/   (배포 사이트)
// 기준 사주: 음력 1987-12-19 07:42 남자 '김채우', MBTI INFJ → 명식 壬辰(시) 辛卯(일) 甲寅(월) 戊辰(년)
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const arg = process.argv[2];
const url = arg ? (/^https?:|^file:/.test(arg) ? arg : pathToFileURL(resolve(arg)).href) : pathToFileURL(join(root, "index.html")).href;
const outDir = join(root, ".verify");
mkdirSync(outDir, { recursive: true });

const errors = [];
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 414, height: 860 } });
page.on("pageerror", (e) => errors.push("[pageerror] " + String(e).slice(0, 200)));
page.on("console", (m) => { if (m.type() === "error" || m.type() === "warning") errors.push(`[${m.type()}] ${m.text().slice(0, 200)}`); });

await page.goto(url, { waitUntil: "load", timeout: 60000 });
await page.waitForTimeout(2500);
const bootHidden = await page.evaluate(() => { const b = document.getElementById("boot"); return !b || getComputedStyle(b).display === "none"; });
await page.screenshot({ path: join(outDir, "1_landing.png") });

await page.getByText("음력", { exact: true }).click();
const nums = page.locator("input[type=number]");
for (const [i, v] of ["1987", "12", "19", "7", "42"].entries()) await nums.nth(i).fill(v);
await page.getByPlaceholder("예) 김채우").fill("김채우");
await page.locator("select").selectOption("INFJ");
await page.getByText("사주 풀이 시작하기").click();
for (let i = 0; i < 15; i++) {
  await page.waitForTimeout(1000);
  if ((await page.innerText("body")).includes("삼신이 건네는 마지막 말")) break;
}
await page.waitForTimeout(1500);
const body = await page.innerText("body");
await page.screenshot({ path: join(outDir, "2_result.png") });

let pdfOk = false;
try { await page.emulateMedia({ media: "print" }); await page.pdf({ path: join(outDir, "print.pdf"), printBackground: true }); pdfOk = true; }
catch (e) { errors.push("[pdf] " + String(e).slice(0, 120)); }
await browser.close();

const mingsik = body.slice(body.indexOf("命 式"), body.indexOf("목(木)")).match(/[甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥]/g)?.join("") ?? "";
const checks = {
  "부팅 화면 사라짐": bootHidden,
  "명식 壬辰 辛卯 甲寅 戊辰": mingsik === "壬辰辛卯甲寅戊辰",
  "첫 장(①) 표시": body.includes("겉과 속은 다른 법"),
  "성향유형 + INFJ 교차해석": body.includes("사주로 본 성향유형") && body.includes("INFJ"),
  "⑰ 다섯 해 합본": body.includes("다섯 해를 한데 묶어"),
  "마지막 장(㉒)": body.includes("삼신이 건네는 마지막 말"),
  "호칭 '채우야'": body.includes("채우야"),
  "할머니 말투": (body.match(/란다/g) || []).length >= 5,
  "PDF 저장 버튼": body.includes("PDF로 저장하기"),
  "인쇄용 PDF 생성": pdfOk,
  "콘솔 경고·오류 없음": errors.length === 0,
};
let failed = 0;
for (const [k, v] of Object.entries(checks)) { console.log((v ? "✅ " : "❌ ") + k); if (!v) failed++; }
if (errors.length) console.log("\n" + errors.join("\n"));
console.log(`\n검증 대상: ${url}\n스크린샷·PDF: ${outDir}`);
process.exit(failed ? 1 : 0);
