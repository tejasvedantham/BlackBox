import {
  Component,
  Input,
  Output,
  EventEmitter,
  ElementRef,
  ViewChild,
  signal,
} from "@angular/core";
import {
  architecture,
  schema,
  sequence,
  path,
  Box,
  Graph,
  Inspection,
  Row,
  Trace,
  Wire,
} from "./graph";

@Component({
  selector: "bb-diagrams",
  template: `
    @if (error()) {
      <p role="alert">
        {{ error() }}
        <button class="retry" (click)="load()">Retry inspection</button>
      </p>
    } @else if (data(); as model) {
      <div class="diagram-tabs">
        @for (v of views; track v) {
          <button [attr.aria-pressed]="view() === v" (click)="choose(v)">
            {{ v }}
          </button>
        }
      </div>
      <div class="diagram-panel">
        <div class="diagram-tools">
          @if (view() !== "Database ERD") {
            <select
              aria-label="Sample request"
              (change)="changeRequest($any($event.target).value)"
            >
              @for (t of model.traces; track $index) {
                <option [value]="$index" [selected]="t === trace">
                  {{ t.op }} · {{ t.result }}
                </option>
              }
            </select>
          } @else {
            <span
              >{{ model.tables.length }} tables ·
              {{ graph().wires.length }} foreign keys</span
            >
          }
          <div>
            <button aria-label="Zoom out" (click)="zoom(0.8)">−</button>
            <button aria-label="Actual size" (click)="zoom(1 / scale())">
              {{ round(scale() * 100) }}%
            </button>
            <button aria-label="Zoom in" (click)="zoom(1.25)">+</button>
            <button (click)="fit()">Fit</button>
            <button (click)="choose(view())">Reset</button>
          </div>
        </div>
        <div
          class="canvas"
          #stage
          tabindex="0"
          role="region"
          [attr.aria-label]="view() + ' diagram'"
          (pointerdown)="start($event)"
          (pointermove)="move($event)"
          (pointerup)="stop($event)"
          (pointercancel)="drag = null"
          (wheel)="wheel($event)"
          (keydown)="key($event)"
        >
          <div
            class="paper"
            [style.transform]="
              'translate(' + x() + 'px,' + y() + 'px) scale(' + scale() + ')'
            "
          >
            <svg
              width="1"
              height="1"
              style="overflow:visible"
              aria-hidden="true"
            >
              <defs>
                <marker
                  id="tip"
                  markerWidth="7"
                  markerHeight="7"
                  refX="6"
                  refY="3.5"
                  orient="auto"
                >
                  <path d="M0 0 7 3.5 0 7Z" fill="#70746e" />
                </marker>
              </defs>
              @if (view() === "Sequence") {
                @for (n of graph().nodes; track n) {
                  <line
                    [attr.x1]="n.x + n.w / 2"
                    [attr.x2]="n.x + n.w / 2"
                    y1="54"
                    [attr.y2]="graph().bottom"
                    stroke="#acaea8"
                    stroke-dasharray="5 4"
                  />
                }
              }
              @for (w of graph().wires; track w) {
                <path
                  [attr.d]="route(w)"
                  fill="none"
                  [attr.stroke]="highlight(w) ? '#bc411c' : '#838780'"
                  [attr.stroke-width]="highlight(w) ? 2.5 : 1.5"
                  [attr.stroke-dasharray]="w.reply ? '5 4' : null"
                  marker-end="url(#tip)"
                >
                  <title>{{ w.label }}</title>
                </path>
              }
            </svg>
            @for (n of graph().nodes; track n; let i = $index) {
              <section
                class="object"
                [class.active]="active() === n"
                [style.left.px]="n.x"
                [style.top.px]="n.y"
                [style.width.px]="n.w"
              >
                <button
                  class="object-title"
                  [attr.data-handle]="i"
                  (click)="inspect($event, n, n)"
                >
                  <small>{{ n.note }}</small><b>{{ n.label }}</b>
                </button>
                @for (row of n.rows; track $index) {
                  <button
                    class="object-row"
                    [class.selected-row]="selected() === row"
                    (click)="inspect($event, row, n)"
                    [title]="row.detail || row.label"
                  >
                    <span>{{ row.label }}</span><small>{{ row.note }}</small>
                  </button>
                }
              </section>
            }
            @if (view() === "Sequence") {
              @for (w of graph().wires; track w; let index = $index) {
                <button
                  class="message"
                  [class.selected-row]="selected() === w"
                  [style.left.px]="center(w)"
                  [style.top.px]="w.y! - (w.a === w.b ? 17 : 28)"
                  (click)="inspect($event, w, w.a)"
                  [title]="w.label"
                >
                  <small>{{ index + 1 }}</small>{{ w.label }}
                </button>
              }
            }
          </div>
          @if (!graph().nodes.length) {
            <p>No SQLite tables found in this service.</p>
          }
        </div>
        @if (selected(); as pick) {
          <div class="inspector" #inspector>
            <div>
              <b>{{ pick.label }}</b><button
                aria-label="Close details"
                (click)="clear()"
              >
                ×
              </button>
            </div>
            @if (info()) {
              <p>{{ info() }}</p>
            }
            @if (lines().length) {
              <pre>{{ lines().join("\\n") }}</pre>
            }
            @if (related().length) {
              <small>Related recording evidence</small>
              @for (e of related(); track e.id) {
                <button class="chip" (click)="evidence.emit(e.id)">
                  {{ stamp(e) }} · {{ e.action }}
                </button>
              }
            }
          </div>
        } @else {
          <div class="hint">
            Drag headers to move, drag the background to pan. Select an item for
            details.
          </div>
        }
      </div>
      <p class="caption">
        @if (view() !== "Database ERD" && trace.steps.length === 120) {
          Showing up to 120 events.
        }
        @switch (view()) {
          @case ("Architecture") {
            Request path through one generated service. Functions and tables are
            grouped by first use. Dashed lines show the response.
          }
          @case ("Database ERD") {
            SQLite schema from the isolated copy. Arrows point from foreign keys
            (FK) to referenced columns. PK marks primary keys.
          }
          @default {
            Sample request in execution order. Select grouped calls to see each
            function or SQL operation. Dashed arrows show the response.
          }
        }
      </p>
    } @else {
      <p role="status">Inspecting a private local copy of the saved backend…</p>
    }
  `,
})
export class Diagrams {
  @Input() detail: any;
  @Output() evidence = new EventEmitter<string>();
  @ViewChild("inspector") inspector?: ElementRef<HTMLDivElement>;
  @ViewChild("stage") stage?: ElementRef<HTMLDivElement>;
  views = ["Architecture", "Database ERD", "Sequence"];
  view = signal("Architecture");
  data = signal<Inspection | null>(null);
  error = signal("");
  graph = signal<Graph>({ nodes: [], wires: [], bottom: 0 });
  trace!: Trace;
  selected = signal<Row | Wire | null>(null);
  active = signal<Box | null>(null);
  related = signal<any[]>([]);
  lines = signal<string[]>([]);
  info = signal("");
  scale = signal(1);
  x = signal(0);
  y = signal(0);
  round = Math.round;
  route = path;
  drag: {
    id: number;
    left: number;
    top: number;
    x: number;
    y: number;
    node?: Box;
  } | null = null;
  moved = false;
  private observer?: ResizeObserver;
  private dead = false;
  ngOnInit() {
    this.load();
  }
  ngOnDestroy() {
    this.dead = true;
    this.observer?.disconnect();
  }
  async load() {
    this.error.set("");
    try {
      const res = await fetch(
        "/api/runs/" + this.detail.meta.id + "/diagrams",
        { method: "POST", headers: { "X-BlackBox": "local" } },
      );
      if (!res.ok) throw Error();
      const d: Inspection = await res.json();
      if (this.dead) return;
      // Multiple setup orders can have the same operation and outcome.
      d.traces = d.traces.filter(
        (t, i, all) =>
          i ===
          all.findIndex(
            (o) =>
              o.op === t.op && o.result === t.result && o.status === t.status,
          ),
      );
      this.trace = d.traces.find((t) => t.op === "submit") || d.traces[0];
      if (!this.trace) throw Error();
      this.data.set(d);
      this.choose(this.view());
      requestAnimationFrame(() => {
        if (!this.stage || this.dead) return;
        this.observer = new ResizeObserver(() => this.fit(true));
        this.observer.observe(this.stage.nativeElement);
      });
    } catch {
      this.error.set(
        "Could not inspect this export. Check Docker and the BlackBox runtime.",
      );
    }
  }
  changeRequest(index: string) {
    this.trace = this.data()!.traces[Number(index)];
    this.choose(this.view());
  }
  choose(view: string) {
    this.clear();
    this.view.set(view);
    const data = this.data()!;
    this.graph.set(
      view === "Architecture"
        ? architecture(data, this.trace)
        : view === "Sequence"
          ? sequence(this.trace)
          : schema(data),
    );
    requestAnimationFrame(() => this.fit(true));
  }
  clear() {
    this.selected.set(null);
    this.active.set(null);
  }
  center(w: Wire) {
    return w.a === w.b
      ? w.a.x - 30
      : (w.a.x + w.b.x + w.a.w / 2 + w.b.w / 2) / 2;
  }
  highlight(w: Wire) {
    return (
      this.selected() === w ||
      (this.view() !== "Sequence" && [w.a, w.b].includes(this.active()!))
    );
  }
  fit(initial = false) {
    const el = this.stage?.nativeElement,
      g = this.graph();
    if (!el || !g.nodes.length) return;
    const left = Math.min(...g.nodes.map((n) => n.x)),
      top = Math.min(...g.nodes.map((n) => n.y)) - 24;
    const width = Math.max(...g.nodes.map((n) => n.x + n.w)) - left + 48;
    const height = Math.max(g.bottom, ...g.nodes.map((n) => n.y + n.h)) - top;
    let scale = Math.min(
      (el.clientWidth - 28) / width,
      (el.clientHeight - 32) / height,
      1.15,
    );
    if (initial)
      scale = Math.max(this.view() === "Sequence" ? 0.94 : 0.68, scale);
    this.scale.set(scale);
    this.x.set(
      Math.max(16, (el.clientWidth - width * scale) / 2 + 16) - left * scale,
    );
    this.y.set(
      Math.max(16, (el.clientHeight - height * scale) / 2) - top * scale,
    );
  }
  zoom(factor: number, px?: number, py?: number) {
    const el = this.stage!.nativeElement,
      ox = px ?? el.clientWidth / 2,
      oy = py ?? el.clientHeight / 2;
    const next = Math.max(0.12, Math.min(3, this.scale() * factor));
    this.x.set(ox - ((ox - this.x()) * next) / this.scale());
    this.y.set(oy - ((oy - this.y()) * next) / this.scale());
    this.scale.set(next);
  }
  wheel(e: WheelEvent) {
    if (!e.ctrlKey && !e.metaKey) return;
    e.preventDefault();
    const r = this.stage!.nativeElement.getBoundingClientRect();
    this.zoom(
      Math.exp(-e.deltaY * 0.008),
      e.clientX - r.left,
      e.clientY - r.top,
    );
  }
  key(e: KeyboardEvent) {
    if (!e.key.startsWith("Arrow")) return;
    e.preventDefault();
    this.x.update(
      (v) =>
        v + (e.key === "ArrowLeft" ? 42 : e.key === "ArrowRight" ? -42 : 0),
    );
    this.y.update(
      (v) => v + (e.key === "ArrowUp" ? 42 : e.key === "ArrowDown" ? -42 : 0),
    );
  }
  start(e: PointerEvent) {
    if (e.button !== 0 || this.drag) return;
    this.moved = false;
    const target = (e.target as Element).closest("button");
    if (target && !target.hasAttribute("data-handle")) return;
    const node = target
      ? this.graph().nodes[Number(target.getAttribute("data-handle"))]
      : undefined;
    this.drag = {
      id: e.pointerId,
      left: e.clientX,
      top: e.clientY,
      x: node?.x ?? this.x(),
      y: node?.y ?? this.y(),
      node,
    };
    (target || this.stage!.nativeElement).setPointerCapture(e.pointerId);
  }
  move(e: PointerEvent) {
    const d = this.drag;
    if (!d || d.id !== e.pointerId) return;
    const dx = e.clientX - d.left,
      dy = e.clientY - d.top;
    if (!this.moved && Math.hypot(dx, dy) < 4) return;
    this.moved = true;
    if (d.node) {
      d.node.x = d.x + dx / this.scale();
      if (this.view() !== "Sequence") d.node.y = d.y + dy / this.scale();
    } else {
      this.x.set(d.x + dx);
      this.y.set(d.y + dy);
    }
  }
  stop(e: PointerEvent) {
    if (this.drag?.id === e.pointerId) this.drag = null;
  }
  stamp(e: any) {
    const s = Math.floor(e.start_ms / 1000);
    return (
      (e.source ? "Follow-up " + e.source : "Initial") +
      " " +
      Math.floor(s / 60) +
      ":" +
      String(s % 60).padStart(2, "0")
    );
  }
  inspect(e: MouseEvent, item: Row | Wire, node: Box) {
    if (this.moved && e.detail) return;
    this.active.set(node);
    this.selected.set(item);
    const src = this.detail.files["service.py"].split("\n");
    const steps =
      item.steps ||
      (item === node ? node.rows.flatMap((r) => r.steps || []) : []);
    this.lines.set(
      steps.map(
        (s) =>
          (s.line ? "L" + s.line : "—") +
          "  " +
          s.kind +
          " " +
          s.name +
          "  " +
          (src[s.line - 1] || "").trim().slice(0, 125),
      ),
    );
    this.info.set(
      ("detail" in item && item.detail) ||
        (this.view() === "Database ERD"
          ? ""
          : "Sample · POST /action/" +
            this.trace.op +
            " · " +
            this.trace.result),
    );
    const norm = (s: string) =>
      s
        .toLowerCase()
        .replace(/[^a-z0-9]/g, "")
        .replace(/ies$/, "y")
        .replace(/s$/, "");
    const spec = this.detail.spec;
    const entity = ("entity" in item && item.entity) || node.entity;
    const matches = entity
      ? (spec.entities || []).filter((t: any) => norm(t.name) === norm(entity))
      : (spec.transitions || []).filter((t: any) =>
          t.action
            .toLowerCase()
            .split(/[^a-z]+/)
            .includes(this.trace.op),
        );
    const ids = new Set(matches.flatMap((m: any) => m.evidence || []));
    this.related.set(this.detail.events.filter((v: any) => ids.has(v.id)));
    requestAnimationFrame(() =>
      this.inspector?.nativeElement.scrollIntoView({ block: "nearest" }),
    );
  }
}
