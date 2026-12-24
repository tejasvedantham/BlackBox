// Layout is deterministic. All identifiers and calls come from the inspected export.
export type Step = { kind: string; name: string; line: number };
export type Trace = {
  op: string;
  result: string;
  status: number;
  steps: Step[];
};
type Column = { name: string; type: string; pk: number; notnull: number };
type Table = {
  name: string;
  columns: Column[];
  refs: { from: string; table: string; to: string | null }[];
};
export type Inspection = {
  tables: Table[];
  routes: { method: string; path: string; name: string }[];
  traces: Trace[];
};
export type Row = {
  label: string;
  note?: string;
  steps?: Step[];
  detail?: string;
  entity?: string;
};
export type Box = Row & {
  x: number;
  y: number;
  w: number;
  h: number;
  rows: Row[];
};
export type Wire = {
  a: Box;
  b: Box;
  from?: number;
  to?: number;
  y?: number;
  label?: string;
  steps?: Step[];
  reply?: boolean;
};
export type Graph = { nodes: Box[]; wires: Wire[]; bottom: number };
function box(
  label: string,
  note: string,
  x: number,
  y: number,
  w: number,
  rows: Row[] = [],
): Box {
  return { label, note, x, y, w, h: 54 + rows.length * 25, rows };
}
export function architecture(data: Inspection, trace: Trace): Graph {
  const calls = trace.steps.filter((s) => s.kind === "call");
  const io = trace.steps.filter((s) => s.kind !== "call");
  const names = (steps: Step[]) => [...new Set(steps.map((s) => s.name))];
  const handler = data.routes.find(
    (r) => r.method === "POST" && r.path.startsWith("/action/"),
  );
  const api = box(
    "FastAPI",
    "HTTP interface",
    0,
    0,
    244,
    data.routes.map((r) => ({
      label: r.method + " " + r.path,
      detail: "Handler: " + r.name,
      steps: calls.filter((s) => s.name === r.name),
    })),
  );
  const request = box(trace.op, "Sample request", 0, api.h + 65, 244, [
    { label: "POST /action/" + trace.op, detail: trace.result },
  ]);
  const logic = box(
    "service.py",
    "Functions reached",
    318,
    0,
    250,
    names(calls).map((name) => {
      const steps = calls.filter((s) => s.name === name);
      return { label: name, note: "L" + steps[0].line, steps };
    }),
  );
  const db = box(
    "SQLite",
    "Tables accessed",
    642,
    0,
    256,
    names(io).map((name) => {
      const steps = io.filter((s) => s.name === name);
      return {
        label: name,
        note: [...new Set(steps.map((s) => s.kind))].join(" / "),
        entity: name,
        steps,
      };
    }),
  );
  const result = box(
    trace.status ? "HTTP " + trace.status : "No response",
    "Outcome",
    642,
    db.h + 65,
    256,
    [{ label: trace.result }],
  );
  const wires: Wire[] = [{ a: request, b: api }];
  if (calls.length && handler) wires.push({ a: api, b: logic });
  if (io.length) wires.push({ a: logic, b: db });
  wires.push({ a: logic, b: result, reply: true });
  return { nodes: [request, api, logic, db, result], wires, bottom: 0 };
}
export function schema(data: Inspection): Graph {
  const tables = data.tables;
  const degree = (t: Table) =>
    t.refs.length +
    tables.reduce(
      (n, v) => n + v.refs.filter((r) => r.table === t.name).length,
      0,
    );
  const sorted = [...tables].sort((a, b) => degree(b) - degree(a));
  const nodes: Box[] = [];
  const heights = [0, 0, 0];
  // Place hubs in the middle and distribute their neighbours across both sides.
  for (const t of sorted) {
    const i = nodes.length === 0 ? 1 : heights.indexOf(Math.min(...heights));
    const rows = t.columns.map((c) => {
      const refs = t.refs.filter((r) => r.from === c.name);
      const keys = [c.pk ? "PK" : "", refs.length ? "FK" : ""]
        .filter(Boolean)
        .join(" ");
      return {
        label: c.name,
        note: [keys, c.type].filter(Boolean).join(" · "),
        entity: t.name,
        detail: [
          t.name + "." + c.name,
          c.type,
          c.pk ? "Primary key " + c.pk : "",
          c.notnull ? "NOT NULL" : "",
          ...refs.map(
            (r) => "References " + r.table + "." + (r.to || "primary key"),
          ),
        ]
          .filter(Boolean)
          .join(" · "),
      };
    });
    const n = box(t.name, "Table", i * 355, heights[i], 275, rows);
    n.entity = t.name;
    n.detail = rows.map((r) => r.detail).join("\n");
    heights[i] += n.h + 54;
    nodes.push(n);
  }
  const wires: Wire[] = [];
  for (const t of tables) {
    const a = nodes.find((n) => n.label === t.name)!;
    for (const ref of t.refs) {
      const b = nodes.find((n) => n.label === ref.table);
      if (!b) continue;
      const from = a.rows.findIndex((r) => r.label === ref.from);
      const to = b.rows.findIndex((r) =>
        ref.to ? r.label === ref.to : r.note?.includes("PK"),
      );
      wires.push({
        a,
        b,
        from,
        to,
        label:
          t.name +
          "." +
          ref.from +
          " → " +
          ref.table +
          "." +
          (ref.to || "primary key"),
      });
    }
  }
  return { nodes, wires, bottom: 0 };
}
export function sequence(trace: Trace): Graph {
  const nodes = ["Client", "FastAPI", "service.py", "SQLite"].map((name, i) =>
    box(
      name,
      ["Synthetic request", "HTTP route", "Generated code", "Storage"][i],
      i * 262,
      0,
      164,
    ),
  );
  const wires: Wire[] = [];
  function message(
    i: number,
    j: number,
    label: string,
    steps: Step[] = [],
    reply = false,
  ) {
    wires.push({
      a: nodes[i],
      b: nodes[j],
      y: 104 + wires.length * 49,
      label,
      steps,
      reply,
    });
  }
  message(0, 1, "POST /action/" + trace.op);
  const steps = trace.steps.slice();
  if (steps[0]?.kind === "call") {
    const entry = steps.shift()!;
    message(1, 2, entry.name + "()", [entry]);
  }
  while (steps.length) {
    const group = [steps.shift()!];
    const kind = group[0].kind;
    while (steps[0]?.kind === kind) group.push(steps.shift()!);
    const names = [...new Set(group.map((s) => s.name))];
    // Prefer the actual handler over generic validation helpers in a call group.
    const main =
      kind === "call"
        ? names.find((n) => n === trace.op) ||
          names.find((n) =>
            /pric|calcul|reserv|allocat|validat|transition|authoriz|status|basket/.test(
              n,
            ),
          )
        : undefined;
    const label =
      (main || names[0]) +
      (kind === "call" ? "()" : "") +
      (names.length > 1 ? " + " + (names.length - 1) : "");
    if (kind === "call") message(2, 2, label, group);
    else message(2, 3, kind.toUpperCase() + " " + label, group);
  }
  if (trace.status) message(2, 1, trace.result, [], true);
  message(1, 0, trace.status ? "HTTP " + trace.status : "Exception", [], true);
  return { nodes, wires, bottom: 90 + wires.length * 49 };
}
export function path(w: Wire): string {
  const { a, b } = w;
  if (w.y) {
    const start = a.x + a.w / 2,
      end = b.x + b.w / 2;
    return a === b
      ? "M" + start + " " + (w.y - 12) + "h52v16h-52"
      : "M" + start + " " + w.y + "H" + end;
  }
  const rowY = (n: Box, i?: number) =>
    n.y + (i != null && i >= 0 ? 66 + i * 25 : 28);
  const y1 = rowY(a, w.from),
    y2 = rowY(b, w.to);
  if (Math.abs(a.x - b.x) < Math.max(a.w, b.w)) {
    if (w.from == null) {
      return (
        "M" +
        (a.x + a.w / 2) +
        " " +
        a.y +
        " L" +
        (b.x + b.w / 2) +
        " " +
        (b.y + b.h)
      );
    }
    const bend = Math.max(a.x + a.w, b.x + b.w) + 22 + (w.from % 3) * 7;
    return (
      "M" + (a.x + a.w) + " " + y1 + "H" + bend + "V" + y2 + "H" + (b.x + b.w)
    );
  }
  const dir = a.x < b.x ? 1 : -1;
  const x1 = a.x + (dir === 1 ? a.w : 0),
    x2 = b.x + (dir === 1 ? 0 : b.w);
  if (Math.abs(a.x - b.x) > 550) {
    const y = Math.min(a.y, b.y) - 22;
    return (
      "M" +
      x1 +
      " " +
      y1 +
      "h" +
      dir * 34 +
      "V" +
      y +
      "H" +
      (x2 - dir * 34) +
      "V" +
      y2 +
      "H" +
      x2
    );
  }
  const mid = (x1 + x2) / 2;
  return (
    "M" +
    x1 +
    " " +
    y1 +
    " C" +
    mid +
    " " +
    y1 +
    " " +
    mid +
    " " +
    y2 +
    " " +
    x2 +
    " " +
    y2
  );
}
