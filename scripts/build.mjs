// 삼신 빌드: src/saju-app.jsx → index.html (라이브러리·CSS를 모두 내장한 단일 파일)
//   npm install && npm run build
// 1) JSX에서 import를 걷어내고 전역(React, ReactDOM, Recharts)을 쓰도록 감싼 뒤 esbuild로 번들
// 2) Tailwind CLI로 src에서 실제로 쓰는 클래스만 CSS로 미리 컴파일
// 3) React · ReactDOM · Recharts UMD 파일과 함께 index.html 하나에 인라인
import { build } from "esbuild";
import { readFileSync, writeFileSync, mkdtempSync, rmSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { tmpdir } from "node:os";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const pkgDir = (name) => dirname(require.resolve(`${name}/package.json`));
const read = (p) => readFileSync(p, "utf8");

// 1) 앱 번들
let src = read(join(root, "src/saju-app.jsx"));
src = src.replace(/^import React[^\n]*\n/, "");
src = src.replace(/import \{\s*Radar[\s\S]*?\} from "recharts";\n/, "");
if (!src.includes("export default function App(){")) throw new Error("src/saju-app.jsx에서 'export default function App(){'를 찾지 못했어요.");
src = src.replace("export default function App(){", "function App(){");
const prelude =
  "const {useState,useMemo,useRef,useEffect}=React;\n" +
  "const {Radar,RadarChart,PolarGrid,PolarAngleAxis,ResponsiveContainer,LineChart,Line,XAxis,YAxis,Tooltip,CartesianGrid,Area,AreaChart}=Recharts;\n";
const mount =
  '\nReactDOM.createRoot(document.getElementById("root")).render(React.createElement(App));\n' +
  'var _b=document.getElementById("boot"); if(_b)_b.style.display="none";\n';
const result = await build({
  stdin: { contents: prelude + src + mount, loader: "jsx", resolveDir: join(root, "src"), sourcefile: "entry.jsx" },
  bundle: true, format: "iife", target: "es2018", charset: "utf8", write: false, logLevel: "warning",
});
const app = result.outputFiles[0].text;

// 2) Tailwind CSS 미리 컴파일
const tmp = mkdtempSync(join(tmpdir(), "samsin-"));
const cssOut = join(tmp, "out.css");
execFileSync(process.execPath, [
  join(pkgDir("tailwindcss"), "lib/cli.js"),
  "-c", join(root, "tailwind.config.cjs"),
  "-i", join(root, "src/tailwind.css"),
  "-o", cssOut, "--minify",
], { cwd: root, stdio: ["ignore", "ignore", "inherit"], env: { ...process.env, BROWSERSLIST_IGNORE_OLD_DATA: "1" } });
const css = read(cssOut);
rmSync(tmp, { recursive: true, force: true });

// 3) 단일 HTML 조립
const react = read(join(pkgDir("react"), "umd/react.production.min.js"));
const reactDom = read(join(pkgDir("react-dom"), "umd/react-dom.production.min.js"));
const recharts = read(join(pkgDir("recharts"), "umd/Recharts.js")); // npm의 Recharts.js가 이미 압축본
// Recharts UMD가 찾는 전역 PropTypes 대용(검사 없이 통과만 시킴)
const propTypesShim = `(function(){function m(){var f=function(){return f};return new Proxy(f,{get:function(t,k){return k==='isRequired'?f:m()},apply:function(){return f}})}
window.PropTypes=new Proxy(function(){return m()},{get:function(){return m()},apply:function(){return m()}});})();`;
// 인라인 스크립트에서는 .map 파일을 찾을 수 없으니 sourceMappingURL 주석은 지운다
const blk = (js) => "<script>\n" + js.replace(/\n?\/\/# sourceMappingURL=\S+\s*$/, "").replaceAll("</script", "<\\/script") + "\n</script>\n";

const html =
  '<!DOCTYPE html>\n<html lang="ko">\n<head>\n<meta charset="utf-8"/>\n' +
  '<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no"/>\n' +
  '<title>2027 정미년 새해 운세 · 삼신</title>\n<meta name="description" content="삼신할머니가 봐주는 2027 정미년(붉은 양의 해) 새해 운세 · 사주 풀이"/>\n' +
  "<style>html,body{margin:0;background:#0c0a09;}#boot{position:fixed;inset:0;display:flex;flex-direction:column;gap:14px;align-items:center;justify-content:center;background:#0c0a09;color:#e3c878;font-family:serif;letter-spacing:.3em;z-index:9999;}#boot small{font-size:11px;color:#8a7a5e;letter-spacing:.05em;}</style>\n" +
  "<style>" + css + "</style>\n" +
  '</head>\n<body>\n<div id="root"></div>\n<div id="boot">삼 신 을 &nbsp; 깨 우 는 &nbsp; 중 …<small>잠시만 기다려 주세요</small></div>\n' +
  blk(react) + blk(reactDom) + blk(propTypesShim) + blk(recharts) + blk(app) +
  "</body>\n</html>\n";

writeFileSync(join(root, "index.html"), html);
console.log(`index.html 생성 완료 · ${(Buffer.byteLength(html) / 1048576).toFixed(2)}MB · CSS ${(css.length / 1024).toFixed(1)}KB`);
