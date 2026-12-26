/** What comes in, as one line of JSON, and what goes out, as many. */

export interface Named {
  id: string;
  means: string;
}

export interface Unit {
  id: string;
  /** What to look at and why, in words. */
  task: string;
  /** What it can report something in. The others are for others, and here to be read. */
  files: string[];
  /** Shown from the start. More can be asked for. */
  show: { file: string; first: number; last: number }[];
  /** Findings of the static analysis that something can be said about. */
  about?: Named[];
}

export interface Job {
  server: {
    url: string;
    model: string;
    key?: string;
    /** Tokens that fit into one conversation. */
    room: number;
    /** `chat_template_kwargs.enable_thinking`, for servers that know it. */
    thinking?: boolean;
  };
  folder: string;
  state: string;
  instructions: string;
  categories: Named[];
  units: Unit[];
  /** Code with something wrong in it that is plain to see, to find out whether the model still
   * says so after it has read what it was given. */
  probe?: { file: string; text: string; category: string };
  /** What it is to say at the end, if not what the code is for. */
  summary?: string;
  /** ``looks`` is how often it can ask for more than it was shown. */
  limits: { turns: number; looks: number; at_once: number; findings: number };
}

export type Severity = "high" | "medium" | "low";

export interface Finding {
  file: string;
  line: number;
  end_line: number;
  quote: string;
  category: string;
  severity: Severity;
  sure: "yes" | "partly" | "no";
  title: string;
  message: string;
  about?: string;
}

export type Event =
  | { event: "begin"; units: number; model: string }
  | { event: "unit"; unit: string; state: "running" | "waiting" }
  | { event: "finding"; unit: string; call: string; finding: Finding }
  | { event: "read"; unit: string; file: string; first: number; last: number }
  | { event: "rejected"; unit: string; why: string }
  | { event: "trouble"; unit: string; what: string }
  | {
      event: "unit";
      unit: string;
      state: "done" | "failed";
      why?: string;
      summary?: string;
      unsure?: string;
      /** Whether it found what was put there for it to find. */
      probe?: boolean;
      tokens: { in: number; out: number };
    }
  | { event: "end"; stopped: boolean };

export function tell(event: Event): void {
  process.stdout.write(`${JSON.stringify(event)}\n`);
}
