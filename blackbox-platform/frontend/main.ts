import "@angular/compiler";
import { Component, signal } from "@angular/core";
import { bootstrapApplication } from "@angular/platform-browser";

@Component({
  selector: "app-root",
  template: ` <aside>
      <strong><i></i>BlackBox</strong>
      <button class="new" (click)="create()">＋　New experiment</button>
      <h3>Recent runs</h3>
      @for (r of runs(); track r.id) {
        <button class="run" [class.chosen]="id === r.id" (click)="select(r.id)">
          <b>{{ r.arm }}</b><span
            >{{ r.title || names[r.arm]
            }}<small>{{ r.provider }} · {{ r.id.slice(0, 8) }}</small></span
          ><mark [class.good]="r.state === 'frozen'"></mark>
        </button>
      }
    </aside>
    <main>
      <header>
        Reconstruction lab <span>/</span>
        {{ id ? id.slice(0, 8) : "New experiment" }}
        <small>Local workspace</small>
      </header>
      @if (error()) {
        <p role="alert">{{ error() }}</p>
      }
      @if (!id) {
        <h3>Experiment Zero</h3>
        <h1>Reconstruct a backend</h1>
        <p>
          Choose what the investigator can observe. Each run starts with an
          empty database.
        </p>
        <form (submit)="start($event)">
          <div class="choices">
            @for (a of ["A", "B", "C"]; track a) {
              <button
                type="button"
                (click)="arm.set(a)"
                [class.picked]="a === arm()"
              >
                <b>{{ a }}</b>
                <h2>{{ names[a] }}</h2>
                {{ descriptions[a] }}
              </button>
            }
          </div>
          <article>
            <h2>Run settings</h2>
            <label
              >Experiment name<input
                name="title"
                maxlength="64"
                placeholder="Meridian pilot"
            /></label>
            <label
              >Provider<select
                #provider
                (change)="
                  live.set(provider.value === 'live');
                  local.set(provider.value === 'local')
                "
              >
                <option value="fixture">Offline fixture</option>
                <option value="local">Local OCR · Apple Vision</option>
                <option value="live" [disabled]="!liveEnabled()">
                  GPT-6.3 Astra {{ liveEnabled() ? "" : "· disabled offline" }}
                </option>
              </select></label
            >
            @if (local()) {
              <p>
                Reads a Meridian recording on this Mac. Fits pricing formulas to
                a fixed order service. No AI calls.
              </p>
              @if (arm() !== "A") {
                <label
                  >Walkthrough<input
                    type="file"
                    name="video"
                    required
                    accept=".mp4,.mov,.webm"
                /></label>
              }
            } @else if (live()) {
              <label>Scenario set<select name="extended">
                <option value="false">Pilot · 40 scenarios</option>
                <option value="true">Extended · 150 scenarios</option>
              </select></label>
              <label>Recording analysis<select name="sampled">
                <option value="true">Sampled frames and audio</option>
                <option value="false">Hosted video reads</option>
              </select></label>
              <p>Use the same settings for A, B and C. Sampling can miss brief
                changes. Hosted video requires a $17.34 reservation per read.</p>
              @if (budget(); as b) {
                <p>Local allowance remaining after reservations
                  USD {{ (b.available_cents / 100).toFixed(2) }}.
                  Provider credit is separate.</p>
              }
              @if (arm() !== "A") {
                <label
                  >Walkthrough<input
                    name="video"
                    type="file"
                    accept=".mp4,.mov,.webm"
                    required
                /></label>
              }
              <label
                >Budget in US cents<input
                  type="number"
                  name="budget"
                  required
                  min="1"
              /></label>
              <label
                ><input name="approved" type="checkbox" value="true" required />
                I approve sending these synthetic inputs to OpenAI.</label
              >
            } @else {
              <p>
                Uses a fixed test service with incomplete pricing. No uploads or
                AI calls. The score checks the evaluator only.
              </p>
            }
            <button class="new" [disabled]="busy()">Start run　→</button>
          </article>
        </form>
      } @else if (detail(); as d) {
        <h3>
          {{
            d.meta.provider === "live"
              ? "GPT-6.3 Astra"
              : d.meta.provider === "local"
                ? "Local OCR · pricing baseline"
                : "Offline fixture · no AI inference"
          }}
          / Arm {{ d.meta.arm }}
          {{ d.meta.extended ? "· Extended" : "· Pilot" }}
          {{ d.meta.replay ? "· Archived replay" : "" }}
          {{ d.meta.sampled ? "· Sampled" : "" }}
        </h3>
        <h1>
          {{ d.meta.title || names[d.meta.arm] }} <em>{{ d.meta.state }}</em>
        </h1>
        <div class="metrics">
          @for (
            m of [
              ["Observed events", d.events.length],
              ["Rules", d.spec.rules?.length || 0],
              ["Follow-ups", d.meta.revision || 0],
              ["Elapsed", elapsed(d.meta)],
              [
                "Estimated / cap",
                "$" +
                  (d.meta.spent / 100).toFixed(2) +
                  " / $" +
                  d.meta.limits.cents / 100,
              ],
              [
                "Checks",
                d.scores.length
                  ? d.scores[0].passed + " / " + d.scores[0].total
                  : "Unscored",
              ],
            ];
            track m[0]
          ) {
            <span
              >{{ m[0] }}<b>{{ m[1] }}</b></span
            >
          }
        </div>
        <nav>
          @for (t of tabs; track t) {
            <button [class.selected]="tab() === t" (click)="tab.set(t)">
              {{ t }}
            </button>
          }
        </nav>
        @if (d.meta.state === "credit-exhausted") {
          <article>
            <h2>Run paused</h2>
            <p>OpenAI reported no available API credit. Your progress is saved.
              Resume once credit is available. The local testing limit still applies.</p>
          </article>
        }
        @if (d.meta.state === "awaiting-evidence") {
          <article>
            <h2>Additional evidence requested</h2>
            @for (q of d.spec.questions; track $index) {
              <p>{{ q.instructions }}</p>
            }
          </article>
        }
        @if (tab() === "Evidence") {
          <div class="grid">
            <article>
              <h2>Timeline</h2>
              @for (e of d.events; track e.id) {
                <button
                  class="event"
                  [class.chosen]="event()?.id === e.id"
                  (click)="seek(e)"
                >
                  <small>{{ timecode(e) }}</small>{{ e.action }}
                </button>
              } @empty {
                <p>No recorded events.</p>
              }
            </article>
            <article>
              @if (d.sources) {
                <video
                  controls
                  [src]="'/api/runs/' + id + '/video/' + (event()?.source || 0)"
                ></video>
              }
              @if (event(); as e) {
                <h2>{{ e.screen }} · {{ e.action }}</h2>
                @for (k of keys(e.after); track k) {
                  @if (k !== "visible") {
                    <div class="fact">
                      <span>{{ k }}</span><span>{{
                        value(k, e.before[k])
                      }}</span
                      >→ <b>{{ value(k, e.after[k]) }}</b>
                    </div>
                  }
                }
                <details>
                  <summary>Observation details</summary>
                  <pre>{{ format(e) }}</pre>
                </details>
              } @else {
                <p>Select an event to inspect the state change.</p>
              }
            </article>
          </div>
        }
        @if (tab() === "Rules") {
          @for (r of d.spec.rules; track r.id) {
            <article>
              <h3>{{ r.status }} · {{ r.scope }}</h3>
              <h2>{{ r.predicate }} → {{ r.effect }}</h2>
              <p>{{ r.assumption }}</p>
              @for (ref of r.evidence.concat(r.conflicts); track $index) {
                <button class="chip" (click)="link(ref)">
                  ↗ {{ timecode(find(ref)) }}
                </button>
              }
              <details>
                <summary>Alternatives and checks</summary>
                <pre>{{ format(r) }}</pre>
              </details>
            </article>
          }
          <details>
            <summary>Changes in this revision</summary>
            <pre>{{ format(d.changes) }}</pre>
          </details>
        }
        @if (tab() === "Model") {
          <article>
            <h2>Proposed relationships</h2>
            @for (n of d.spec.entities; track n.name) {
              <div class="rel">
                <button class="chip" (click)="node.set(n)">{{ n.name }}</button>
                → {{ n.relationships.join(", ") || "No outgoing links" }}
              </div>
            }
            @if (node()) {
              <pre>{{ format(node()) }}</pre>
            }
          </article>
          @for (t of d.spec.transitions; track $index) {
            <article>
              <h3>{{ t.entity }}</h3>
              <h2>
                {{ t.preconditions.join(", ") }} → {{ t.action }} →
                {{ t.outcome }}
              </h2>
              <p>{{ t.effects.join(", ") }}</p>
            </article>
          }
        }
        @if (tab() === "Source") {
          @for (file of keys(d.files); track file) {
            <details>
              <summary>{{ file }}</summary>
              <pre>{{ d.files[file] }}</pre>
            </details>
          } @empty {
            <p>Files appear after verification and freeze.</p>
          }
        }
        @if (tab() === "Results") {
          @for (summary of d.scores; track $index) {
            <article>
              <h2>Frozen comparison · {{ summary.total }} scenarios</h2>
              @for (arm of keys(summary.arms); track arm) {
                <div class="bar">
                  <span>{{ names[arm] }}</span><progress
                    [value]="summary.arms[arm]"
                    [max]="summary.total"
                  ></progress
                  ><b>{{ summary.arms[arm] }} / {{ summary.total }}</b>
                </div>
              }
            </article>
            <article>
              <h2>Arm {{ d.meta.arm }} by category</h2>
              @for (group of keys(summary.group); track group) {
                <div class="bar">
                  <span>{{ group }}</span><progress
                    [value]="summary.group[group][0]"
                    [max]="summary.group[group][1]"
                  ></progress
                  ><b
                    >{{ summary.group[group][0] }} /
                    {{ summary.group[group][1] }}</b
                  >
                </div>
              }
            </article>
            <h2>First difference in each failed case</h2>
            @for (k of keys(summary.first_divergences); track k) {
              <details>
                <summary>
                  {{ k }} · {{ summary.first_divergences[k].rule }}
                </summary>
                @for (
                  row of diff(summary.first_divergences[k]);
                  track row.field
                ) {
                  <div class="fact">
                    <span>{{ row.field }}</span><span
                      >Expected {{ row.expected }}</span
                    >→<b>{{ row.actual }}</b>
                  </div>
                }
                <details>
                  <summary>Show transaction and responses</summary>
                  <pre>{{ format(summary.first_divergences[k]) }}</pre>
                </details>
              </details>
            }
          } @empty {
            <p>
              Scores appear here after the independent evaluator compares three
              frozen exports.
            </p>
          }
        }
        @if (tab() === "Run log") {
          <article>
            @for (line of log(); track $index) {
              <p>{{ line }}</p>
            }
            <pre>{{ format(d.meta) }}</pre>
          </article>
        }
        <footer>
          @if (d.active) {
            <button (click)="act('cancel')">Cancel run</button>
          } @else {
            @if (d.meta.state === "frozen") {
              <a class="new" [href]="'/api/runs/' + id + '/export'"
                >Export backend ↓</a
              >
            } @else {
              <form (submit)="restart($event)">
                @if (d.meta.state === "awaiting-evidence") {
                  <input type="file" name="video" />
                  <label
                    ><input name="finish" type="checkbox" value="true" /> Finish
                    with available evidence</label
                  >
                }
                @if (d.meta.provider === "live") {
                  <label
                    ><input
                      type="checkbox"
                      name="approved"
                      required
                      value="true"
                    />Approve remote processing</label
                  >
                }
                <button>Resume run</button>
              </form>
            }
            <button (click)="remove()">Delete run</button>
          }
        </footer>
      }
    </main>`,
})
class App {
  names: any = { A: "Brief only", B: "Observation", C: "Investigation" };
  descriptions: any = {
    A: "Use the task description alone.",
    B: "Include a recorded walkthrough.",
    C: "Allow targeted follow-up clips.",
  };
  runs = signal<any[]>([]);
  detail = signal<any>(null);
  node = signal<any>(null);
  event = signal<any>(null);
  arm = signal("B");
  local = signal(false);
  live = signal(false);
  liveEnabled = signal(false);
  error = signal("");
  busy = signal(false);
  log = signal<string[]>([]);
  id = "";
  stream?: EventSource;
  tabs = ["Evidence", "Rules", "Model", "Source", "Results", "Run log"];
  tab = signal("Evidence");
  keys = Object.keys;
  format = (v: any) => JSON.stringify(v, null, 2);
  elapsed = (m: any) =>
    Math.round(m.elapsed_seconds ?? m.updated - m.started) + "s";
  budget = signal<any>(null);
  constructor() {
    this.list();
    const key = location.hash.slice(1);
    if (/^[a-f0-9]{32}$/.test(key)) this.select(key);
  }
  async list() {
    const config = await (await fetch("/api/config")).json();
    this.liveEnabled.set(config.live);
    this.budget.set(config.budget);
    this.runs.set(await (await fetch("/api/runs")).json());
  }
  async refresh(id: string) {
    const res = await fetch("/api/runs/" + id);
    if (!res.ok) {
      if (this.id === id) {
        this.create();
        this.error.set("Run unavailable");
      }
      return;
    }
    const data = await res.json();
    if (id === this.id) this.detail.set(data);
  }
  select(id: string) {
    this.create();
    this.id = id;
    location.hash = id;
    this.refresh(id);
    const s = (this.stream = new EventSource("/api/runs/" + id + "/events"));
    s.onmessage = (e) => {
      this.log.update((v) => [...v, JSON.parse(e.data).join(" ")]);
      this.refresh(id);
    };
    s.addEventListener("settled", () => {
      s.close();
      this.refresh(id);
      this.list();
    });
  }
  create() {
    this.stream?.close();
    this.id = "";
    location.hash = "";
    this.live.set(false);
    this.local.set(false);
    this.error.set("");
    this.tab.set("Evidence");
    this.log.set([]);
    this.node.set(null);
    this.detail.set(null);
    this.event.set(null);
  }
  async post(url: string, body?: FormData, method = "POST") {
    this.busy.set(true);
    this.error.set("");
    try {
      const response = await fetch("/api/runs" + url, {
        method,
        body,
        headers: { "X-BlackBox": "local" },
      });
      const data = await response.json();
      if (!response.ok)
        throw Error(
          typeof data.detail === "string"
            ? data.detail
            : "Check the run settings",
        );
      if (data.id) this.select(data.id);
      await this.list();
      return true;
    } catch (e) {
      this.error.set(String(e));
      return false;
    } finally {
      this.busy.set(false);
    }
  }
  start(e: SubmitEvent) {
    e.preventDefault();
    const f = new FormData(e.target as HTMLFormElement);
    f.set("arm", this.arm());
    f.set("local", String(this.local()));
    f.set("live", String(this.live()));
    this.post("", f);
  }
  restart(e: SubmitEvent) {
    e.preventDefault();
    const f = new FormData(e.target as HTMLFormElement);
    if (!(f.get("video") as File)?.size) f.delete("video");
    this.post("/" + this.id + "/resume", f);
  }
  act(action: string) {
    this.post("/" + this.id + "/" + action);
  }
  async remove() {
    if (
      confirm("Delete this run and its local export?") &&
      (await this.post("/" + this.id, undefined, "DELETE"))
    )
      this.create();
  }
  value(k: string, n: any) {
    if (n === undefined) return "—";
    return ["subtotal", "total", "tax", "discount", "price"].includes(k) &&
      typeof n === "number"
      ? "$" + (n / 100).toFixed(2)
      : String(n);
  }
  find(id: string) {
    return this.detail().events.find((event: any) => event.id === id);
  }
  timecode(e: any) {
    if (!e) return "Unlinked";
    const t = Math.floor(e.start_ms / 1000);
    return (
      (e.source ? "Follow-up " + e.source : "Initial") +
      " · " +
      Math.floor(t / 60) +
      ":" +
      String(t % 60).padStart(2, "0")
    );
  }
  diff(record: any) {
    const rows: any[] = [];
    const visit = (a: any, b: any, path: string) => {
      if (a === b || rows.length >= 10) return;
      if (a && b && typeof a === "object" && typeof b === "object") {
        for (const k of new Set([...Object.keys(a), ...Object.keys(b)]))
          visit(a[k], b[k], path ? path + "." + k : k);
      } else
        rows.push({
          field: path || "Response",
          expected: a === undefined ? "missing" : JSON.stringify(a),
          actual: b === undefined ? "missing" : JSON.stringify(b),
        });
    };
    visit(record.expected, record.actual, "");
    return rows;
  }
  link(id: string) {
    const e = this.detail().events.find((v: any) => v.id === id);
    if (e) this.seek(e);
  }
  seek(e: any) {
    this.event.set(e);
    this.tab.set("Evidence");
    setTimeout(() => {
      const v = document.querySelector("video");
      document
        .querySelector(".event.chosen")
        ?.scrollIntoView({ block: "nearest" });
      if (v)
        v.currentTime =
          (e.start_ms + Math.min(900, (e.end_ms - e.start_ms) / 2)) / 1000;
    }, 60);
  }
}
bootstrapApplication(App);
