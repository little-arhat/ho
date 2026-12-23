// Manuscript paper (原稿用紙), written across: lays an essay out square by
// square, as the writing page's rules say (content/writing.toml):
//   the title starts after three blank squares; the name sits at the right
//   end of its line (a space in it is a blank square) with two blank squares
//   after it; each paragraph starts on a new line with one blank square;
//   every character takes a square, but two half-width digits or letters
//   share one; 。、」 and the like never start a line: they join the last
//   square of the line before; 「 never ends a line. 。or 、before 」 share
//   its square.
// Pure: no DOM. A cell is a string, "" when blank.

export const COLS = 20;
const TITLE_INDENT = 3;
const NAME_AFTER = 2;
const CLOSING = /^[。、，．」』）〕】]/u;
const OPENING = /[「『（〔【]$/u;
const SPACE = /^[\s　]$/u;

// The squares a run of text fills, in order.
export function squares(text) {
  const out = [];
  const chars = [...text];
  for (let i = 0; i < chars.length; i++) {
    const c = chars[i];
    if (/[0-9A-Za-z]/.test(c) && /[0-9A-Za-z]/.test(chars[i + 1] ?? "")) {
      out.push(c + chars[++i]);
    } else if (/[。、]/u.test(c) && /[」』]/u.test(chars[i + 1] ?? "")) {
      out.push(c + chars[++i]);
    } else {
      out.push(SPACE.test(c) ? "" : c);
    }
  }
  return out;
}

// Write squares onto the rows from column `col` of a fresh line.
function flow(rows, cells, col, cols) {
  let row = Array(cols).fill("");
  rows.push(row);
  for (const cell of cells) {
    if (col === cols) {
      if (cell && CLOSING.test(cell)) { row[cols - 1] += cell; continue; }
      row = Array(cols).fill("");
      rows.push(row);
      col = 0;
    }
    if (cell && OPENING.test(cell) && col === cols - 1) {
      row = Array(cols).fill("");
      rows.push(row);
      col = 0;
    }
    row[col++] = cell;
  }
}

export function layout({ title = "", name = "", paragraphs = [] }, cols = COLS) {
  const rows = [];
  if (title.trim()) flow(rows, squares(title.trim()), TITLE_INDENT, cols);
  const nameCells = squares(name.trim());
  if (nameCells.length) {
    const cells = [...nameCells, ...Array(NAME_AFTER).fill("")];
    if (cells.length <= cols) rows.push([...Array(cols - cells.length).fill(""), ...cells]);
    else flow(rows, nameCells, 0, cols);
  }
  for (const p of paragraphs) {
    const text = p.replace(/^[\s　]+/u, "").trimEnd();
    if (text) flow(rows, ["", ...squares(text)], 0, cols);
  }
  return rows;
}

// Paragraphs as typed: one per line, blank lines ignored.
export const paragraphsOf = (text) => text.split(/\r?\n/).filter((p) => p.trim());

// How much of the body is written: characters (not blank squares) and lines.
export function measure(paragraphs, cols = COLS) {
  const rows = layout({ paragraphs }, cols);
  const chars = rows.flat().reduce((n, cell) => n + [...cell].length, 0);
  return { chars, lines: rows.length };
}
