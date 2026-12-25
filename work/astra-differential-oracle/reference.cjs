// By Astra (OpenAI), task by Muse Wonder (Meta).
const { Terminal } = require(process.argv[2]);
const readline = require("node:readline");
const CSI = "\x1b[";
const controls = {
  i: "\n",
  v: "\x1bM",
  s: "\x1b7",
  u: "\x1b8",
  q: CSI + "18t" + CSI + "6n",
  x: CSI + "?47h",
  y: CSI + "?47l",
  A: CSI + "?1049h",
  B: CSI + "?1049l",
  C: CSI + "?1047h",
  D: CSI + "?1047l",
  R: CSI + "?5h",
  S: CSI + "?5l",
};
const flags = [
  "isBold",
  "isDim",
  "isItalic",
  "isUnderline",
  "isBlink",
  "isInverse",
  "isInvisible",
  "isStrikethrough",
];
function color(cell, side) {
  if (cell["is" + side + "Default"]()) return 0;
  return (
    cell["get" + side + "Color"]() +
    (cell["is" + side + "RGB"]() ? 16777216 : 1)
  );
}
async function replay({ size, hex, ops }) {
  const [cols, rows, rowCap, byteCap] = size;
  const capacity = (width) =>
    byteCap === undefined
      ? rowCap
      : Math.min(rowCap, Math.floor(byteCap / (32 * width)));
  const t = new Terminal({
    cols,
    rows,
    scrollback: capacity(cols),
    allowProposedApi: true,
    logLevel: "off",
  });
  const write = (data) => new Promise((resolve) => t.write(data, resolve));
  if (hex !== undefined) await write(Buffer.from(hex, "hex"));
  else {
    let pending = "";
    for (const [op, a, b] of ops) {
      if (op === "z") {
        if (pending) await write(pending);
        pending = "";
        t.resize(a, b);
        t.options.scrollback = capacity(a);
      } else if (op in controls) pending += controls[op];
      else if (op === "p") pending += a;
      else if (op === "m" || op === "r") {
        const pos = (n, limit) => Math.max(1, Math.min(n + 1, limit));
        pending +=
          CSI +
          pos(a, t.rows) +
          ";" +
          pos(b, op === "m" ? t.cols : t.rows) +
          (op === "m" ? "H" : "r");
      } else if ("hldkj".includes(op)) {
        const code = { h: "@", l: "L", d: "M", k: "K", j: "J" }[op];
        pending += CSI + Math.min(a, 65535) + code;
      } else if (op === "a" && a === 1) pending += CSI + "0;1m";
      else if (!["f", "w", "e"].includes(op)) throw Error("unmapped op " + op);
    }
    if (pending) await write(pending);
  }
  const b = t.buffer.active,
    m = t.modes;
  const modes = [
    m.insertMode,
    m.wraparoundMode,
    m.originMode,
    !t._core.coreService.isCursorHidden,
    m.applicationCursorKeysMode,
    m.applicationKeypadMode,
    m.bracketedPasteMode,
  ].reduce((mask, bit, i) => mask + (bit ? 2 ** i : 0), 0);
  const cells = {},
    wraps = [];
  for (let y = 0; y < b.length; y++) {
    const line = b.getLine(y);
    if (y > 0 && line.isWrapped) wraps.push(y - b.baseY - 1);
    for (let x = 0; x < t.cols; x++) {
      const c = line.getCell(x),
        chars = c.getChars(),
        width = c.getWidth();
      const style = flags.reduce(
        (mask, fn, i) => mask + (c[fn]() ? 2 ** i : 0),
        0,
      );
      const fg = color(c, "Fg"),
        bg = color(c, "Bg");
      if (chars || width !== 1 || style || fg || bg)
        cells[[y - b.baseY, x]] = [chars, width, style, fg, bg];
    }
  }
  const result = {
    active: b.type === "normal" ? "primary" : "alternate",
    history: b.baseY,
    cursor: [b.cursorY, Math.min(t.cols - 1, b.cursorX)],
    modes,
    wraps,
    cells,
  };
  t.dispose();
  return result;
}
(async () => {
  for await (const line of readline.createInterface({ input: process.stdin }))
    console.log(JSON.stringify(await replay(JSON.parse(line))));
})().catch((e) => {
  console.error(e);
  process.exit(1);
});
