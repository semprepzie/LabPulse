import { Activity, Monitor } from "lucide-react";
import "./style.css";
export type Row = Record<string, any>;
export type Seat = Row & {
  id: string;
  alias: string;
  status: string;
  blockers: string[];
  metrics: Row;
  caps: Row;
  run: Row;
};
export type Lab = Row & {
  mode: "sim" | "real";
  seats: Seat[];
  events: Row[];
  jobs: Row[];
  groups: Record<string, string[]>;
  titles: Record<string, string>;
  needs: Record<string, string[]>;
  packages: Record<string, string>;
  scenarios: string[];
  faultOptions: string[];
};
export const time = (t: number) =>
  t
    ? new Date(t * 1000).toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
      })
    : "—";
export function Brand() {
  return (
    <div className="brand">
      <span>
        <Monitor size={32} />
        <Activity size={17} />
      </span>
      LabPulse
    </div>
  );
}
export function Badge({ value }: { value: string }) {
  return (
    <span className={"badge " + (value || "Unknown").split(" ")[0]}>
      {value || "Unknown"}
    </span>
  );
}
export async function api(url: string, body?: Row) {
  const r = await fetch(
    url,
    body
      ? {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-LabPulse": url === "/local" ? "student" : "faculty",
          },
          body: JSON.stringify(body),
        }
      : {},
  );
  if (!r.ok) {
    const e = await r.json().catch(() => ({}));
    throw Error(
      typeof e.detail === "string"
        ? e.detail
        : "Check the form values and try again.",
    );
  }
  return r.json();
}
