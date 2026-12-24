import "@angular/compiler";
import { Component, signal } from "@angular/core";
import { bootstrapApplication } from "@angular/platform-browser";

@Component({
  selector: "app-root",
  template: ` <header>
      <strong>◩　Meridian</strong><span>Operations　/　Sales</span
      ><small
        >{{ candidate ? "Reconstruction" : "Reference" }}　 ·　 Local</small
      >
    </header>
    <main>
      <nav>
        @if (extended()) {
          <label
            >Act as<select
              aria-label="Role"
              #role
              (change)="changeRole(role.value)"
            >
              <option>sales</option>
              <option>manager</option>
              <option>finance</option>
            </select></label
          >
        }

        @for (tab of tabs; track tab) {
          <button [class.current]="view() === tab" (click)="open(tab)">
            {{ tab }}
          </button>
        }
      </nav>
      <section>
        <div class="heading">
          <h1>{{ view() }}</h1>
          <button class="primary" (click)="open('New order')">
            + New order
          </button>
        </div>
        @if (message()) {
          <p role="status">{{ message() }}</p>
        }
        @if (view() === "Orders") {
          <div class="stats">
            <article>
              Confirmed sales<b>{{ money(sales()) }}</b>
            </article>
            <article>
              Orders<b>{{ data().orders.length }}</b>
            </article>
            <article>
              Available units<b>{{ available() }}</b>
            </article>
          </div>
          <table>
            <thead>
              <tr>
                <th>Order</th>
                <th>Customer</th>
                <th>Status</th>
                <th>Total</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              @for (o of data().orders.slice().reverse(); track o.id) {
                <tr>
                  <td>{{ o.id }}</td>
                  <td>{{ name(o.customer) }}</td>
                  <td>
                    <em>{{ o.status }}</em>
                  </td>
                  <td>{{ money(o.total) }}</td>
                  <td>
                    @if (o.status === "Confirmed") {
                      <button (click)="cancel(o.id)">Cancel {{ o.id }}</button>
                    }
                  </td>
                </tr>
              } @empty {
                <tr>
                  <td colspan="5">
                    No orders yet. Add products and customers to begin.
                  </td>
                </tr>
              }
            </tbody>
          </table>
        } @else if (extended() && extra.includes(view())) {
          @if (view() === "Reports") {
            @if (report().error) {
              <p role="alert">{{ report().error }}</p>
            } @else if (report().loading) {
              <p>Loading report…</p>
            } @else {
            <div class="stats">
              @for (k of reportKeys; track k) {
                <article>
                  {{ k
                  }}<b>{{
                    k === "pending" ? report()[k] : money(report()[k])
                  }}</b>
                </article>
              }
            </div>
            }
          } @else if (view() === "Payments") {
            <table>
              <thead>
                <tr>
                  <th>Receipt</th>
                  <th>Invoice</th>
                  <th>Amount</th>
                </tr>
              </thead>
              <tbody>
                @for (p of data().payments; track p.id) {
                  <tr>
                    <td>{{ p.id }}</td>
                    <td>{{ p.invoice }}</td>
                    <td>{{ money(p.amount) }}</td>
                  </tr>
                }
              </tbody>
            </table>
          } @else if (
            ["Invoices", "Open invoices", "Paid invoices"].includes(view())
          ) {
            @for (i of invoices(); track i.id) {
              <article>
                <h2>{{ i.id }} · {{ i.status }}</h2>
                <p>
                  Order {{ i.order }} · {{ money(i.total) }} · Balance
                  {{ money(i.balance) }}
                </p>
                @if (i.balance) {
                  <input
                    [attr.aria-label]="'Payment ' + i.id"
                    type="number"
                    step=".01"
                    #amt
                  /><button (click)="action('pay', i.id, amt.valueAsNumber)">
                    Pay {{ i.id }}
                  </button>
                }
              </article>
            } @empty {
              <article>No invoices here.</article>
            }
          } @else if (view() === "Reservations") {
            @for (p of data().products; track p.id) {
              <article class="line">
                {{ p.name }}<b>{{ p.stock - p.available }} reserved</b>
              </article>
            }
          } @else {
            @for (o of filtered(); track o.id) {
              <article>
                <h2>{{ o.id }} · {{ o.status }}</h2>
                <p>
                  {{ name(o.customer) }} · {{ money(o.total) }} · {{ o.owner }}
                </p>
                @if (o.status === "Pending") {
                  <button (click)="action('approve', o.id)">
                    Approve {{ o.id }}</button
                  ><button (click)="action('reject', o.id)">
                    Reject {{ o.id }}
                  </button>
                }
                @if (o.status === "Confirmed") {
                  <button (click)="action('invoice', o.id)">
                    Invoice {{ o.id }}
                  </button>
                }
                @for (k of keys(o.lines); track k) {
                  <div class="line">
                    {{ k }}<b>{{ o.lines[k] }} units</b>
                  </div>
                }
              </article>
            } @empty {
              <article>No matching orders.</article>
            }
          }
        } @else if (view() === "New order") {
          <div class="split">
            <article>
              <h2>Order details</h2>
              <label
                >Customer<select #who (change)="customer = who.value; quote()">
                  <option value="">Choose customer</option>
                  @for (c of data().customers; track c.id) {
                    <option [value]="c.id">{{ c.name }} · {{ c.tier }}</option>
                  }
                </select></label
              >
              <h2>Line items</h2>
              @for (p of data().products; track p.id) {
                <label class="line"
                  >{{ p.name
                  }}<small
                    >{{ money(p.price) }} · {{ p.available }} available</small
                  ><input
                    type="number"
                    min="0"
                    value="0"
                    [attr.aria-label]="p.name + ' quantity'"
                    #qty
                    (input)="quantity(p.id, qty.valueAsNumber)"
                /></label>
              }
            </article>
            <article>
              <h2>Order summary</h2>
              @for (k of fields; track k) {
                <div class="line">
                  {{ k }} <b>{{ money(totals()?.[k]) }}</b>
                </div>
              }
              <button
                class="primary"
                [disabled]="!totals() || busy()"
                (click)="submit()"
              >
                Submit order
              </button>
            </article>
          </div>
        } @else {
          <form (submit)="save($event)">
            <input
              name="id"
              placeholder="Code"
              aria-label="Code"
              required
            /><input
              name="name"
              placeholder="Name"
              aria-label="Name"
              required
            />
            @if (view() === "Customers") {
              <select name="tier" aria-label="Tier">
                <option>Standard</option>
                <option>Silver</option>
                <option>Gold</option>
              </select>
            } @else {
              <input
                name="category"
                placeholder="Category"
                aria-label="Category"
                required
              /><input
                type="number"
                name="price"
                aria-label="Price"
                placeholder="Price ($)"
                min="0"
                step=".01"
                required
              /><input
                type="number"
                name="stock"
                aria-label="Stock"
                placeholder="Stock"
                min="0"
                required
              />
            }
            <button class="primary">Save</button>
          </form>
          <table>
            <thead>
              <tr>
                @for (key of columns(); track key) {
                  <th>{{ key }}</th>
                }
              </tr>
            </thead>
            <tbody>
              @for (row of rows(); track row.id) {
                <tr>
                  @for (key of columns(); track key) {
                    <td>{{ key === "price" ? money(row[key]) : row[key] }}</td>
                  }
                </tr>
              }
            </tbody>
          </table>
        }
      </section>
    </main>`,
})
class App {
  candidate = location.port === "4400";
  extended = signal(false);
  actor = "sales";
  report = signal<any>({});
  reportKeys = ["confirmed", "pending", "invoiced", "outstanding", "paid"];
  keys = Object.keys;
  extra = [
    "Pending",
    "Confirmed",
    "Rejected",
    "Cancelled",
    "Invoiced",
    "Invoices",
    "Open invoices",
    "Paid invoices",
    "Payments",
    "Reservations",
    "Reports",
  ];
  get tabs() {
    return [
      "Orders",
      "Customers",
      "Inventory",
      ...(this.extended() ? this.extra : []),
    ];
  }
  invoices = () =>
    this.data().invoices.filter(
      (i: any) =>
        this.view() === "Invoices" ||
        (this.view() === "Paid invoices") === (i.balance === 0),
    );
  filtered = () =>
    this.data().orders.filter((o: any) => o.status === this.view());
  async action(op: string, id: string, amount?: number) {
    const result = await this.call(op, {
      id,
      ...(amount === undefined ? {} : { amount: Math.round(amount * 100) }),
    });
    if (!result.error) await this.load();
    this.message.set(result.error || op + " saved · " + result.id);
  }
  view = signal("Orders");
  data = signal<any>({ customers: [], orders: [], products: [] });
  message = signal("");
  totals = signal<any>(null);
  busy = signal(false);
  fields = ["subtotal", "discount", "tax", "total"];
  customer = "";
  lines: Record<string, number> = {};
  seq = 0;
  constructor() {
    this.load();
  }
  money = (v: number) =>
    v == null
      ? "—"
      : (v / 100).toLocaleString("en-US", {
          style: "currency",
          currency: "USD",
        });
  sales = () =>
    this.data().orders.reduce(
      (a: number, o: any) =>
        a + (["Confirmed", "Invoiced"].includes(o.status) ? o.total : 0),
      0,
    );
  available = () =>
    this.data().products.reduce((n: number, p: any) => n + p.available, 0);
  name = (id: string) =>
    this.data().customers.find((c: any) => c.id === id)?.name;
  columns = () =>
    this.view() === "Customers"
      ? ["id", "name", "tier"]
      : ["id", "name", "category", "price", "stock", "available"];
  rows = () =>
    this.view() === "Customers" ? this.data().customers : this.data().products;
  async call(op: string, d: any = {}) {
    try {
      const res = await fetch(
        "http://" +
          location.hostname +
          ":" +
          (this.candidate ? 8400 : location.port === "4210" ? 8010 : 8000) +
          "/action/" +
          op,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(
            this.extended() ? { ...d, actor: this.actor } : d,
          ),
        },
      );
      return res.ok ? await res.json() : { error: "Service error" };
    } catch {
      return { error: "Service unavailable" };
    }
  }
  private reportRequest = 0;
  async refreshReport() {
    const request = ++this.reportRequest;
    this.report.set({ loading: true });
    const result = await this.call("report");
    if (request === this.reportRequest) this.report.set(result);
  }
  changeRole(actor: string) {
    this.actor = actor;
    this.message.set("");
    this.refreshReport();
  }
  async load() {
    const r = await this.call("snapshot");
    if (r.error) this.message.set(r.error);
    else {
      this.extended.set(Array.isArray(r.invoices));
      this.data.set(r);
      if (this.extended()) await this.refreshReport();
    }
  }
  open(tab: string) {
    this.seq++;
    this.message.set("");
    this.view.set(tab);
    this.customer = "";
    this.lines = {};
    this.totals.set(null);
  }
  async save(e: SubmitEvent) {
    e.preventDefault();
    const f = e.target as HTMLFormElement;
    const d: any = Object.fromEntries(new FormData(f));
    if (d.price) {
      d.price = Math.round(Number(d.price) * 100);
      d.stock = Number(d.stock);
    }
    const r = await this.call(d.tier ? "customer" : "product", d);
    if (!r.error) {
      await this.load();
      f.reset();
    }
    this.message.set(r.error || "Saved " + d.name);
  }
  quantity(id: string, n: number) {
    if (n) this.lines[id] = n;
    else delete this.lines[id];
    this.quote();
  }
  async quote() {
    const seq = ++this.seq;
    this.totals.set(null);
    this.message.set("");
    if (!this.customer || !Object.keys(this.lines).length) return;
    const r = await this.call("quote", {
      customer: this.customer,
      lines: this.lines,
    });
    if (seq !== this.seq) return;
    if (r.error)
      this.message.set(r.error === "stock" ? "Insufficient stock" : r.error);
    else this.totals.set(r);
  }
  async submit() {
    this.busy.set(true);
    const r = await this.call("submit", {
      customer: this.customer,
      lines: this.lines,
    });
    this.busy.set(false);
    if (r.error) return this.message.set(r.error);
    await this.load();
    this.open("Orders");
    this.message.set(
      (r.status === "Pending" ? "Review requested · " : "Order confirmed · ") +
        r.id,
    );
  }
  async cancel(id: string) {
    const r = await this.call("cancel", { id });
    await this.load();
    this.message.set(r.error || "Order cancelled · " + id);
  }
}
bootstrapApplication(App);
