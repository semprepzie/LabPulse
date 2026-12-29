import {
  LayoutDashboard,
  Map,
  Grid2X2,
  ClipboardCheck,
  PackagePlus,
  Copy,
  Files,
  Network,
  Armchair,
  Monitor,
  Code,
  Stethoscope,
  Layers,
  Hand,
  Eye,
  Terminal,
  LifeBuoy,
  History,
  Inbox,
  ChartColumn,
  Activity,
  FlaskConical,
  Zap,
  Split,
  MonitorCheck,
  Boxes,
  BookOpen,
  Settings,
  Presentation,
  Wrench,
  Lightbulb,
  LucideIcon,
} from "lucide-react";
type Tool = [string, LucideIcon, string];
export const sections: Record<string, Tool[]> = {
  Overview: [
    ["Faculty Dashboard", LayoutDashboard, "Live laboratory overview"],
    ["Computer Map", Map, "Inspect individual workstations"],
    ["All Tools", Grid2X2, "Browse faculty controls"],
    ["Expo Demo", Presentation, "Launch eight guided scenarios"],
  ],
  "Lab preparation": [
    [
      "Practical Validation",
      ClipboardCheck,
      "Run reference checks and review evidence",
    ],
    [
      "Software Distribution",
      PackagePlus,
      "Preview and install approved packages",
    ],
    [
      "Environment Replication",
      Copy,
      "Compare a working reference and targets",
    ],
    ["File Distribution", Files, "Deliver verified files to workspaces"],
    ["Dependency Analysis", Network, "Explore the impact of a package change"],
    ["Seat Allocation", Armchair, "Match students to compatible computers"],
  ],
  "Live classroom": [
    ["Computer Monitoring", Monitor, "Inspect telemetry and recent trends"],
    ["Coding Errors", Code, "Review student execution errors"],
    [
      "Fault Diagnosis",
      Stethoscope,
      "Separate programming and system evidence",
    ],
    ["Common Incidents", Layers, "Group and correct shared blockers"],
    ["Student Assistance", Hand, "Prioritise and resolve requests"],
    ["Workspace Preview", Eye, "See opt-in snapshots only"],
    ["Output Verification", Terminal, "Compare actual and expected answers"],
    ["Teaching Insights", Lightbulb, "Identify concepts to revisit"],
  ],
  "Recovery & management": [
    ["Repair Planner", Wrench, "Estimate gains from overlapping repairs"],
    ["Workspace Rescue", LifeBuoy, "Restore the latest saved checkpoint"],
    [
      "Environment Rollback",
      History,
      "Restore simulated environment baselines",
    ],
    ["Submission Management", Inbox, "Review submitted exercises"],
    ["Session Reports", ChartColumn, "Print and export session outcomes"],
    ["Activity History", Activity, "Review the laboratory timeline"],
  ],
  Simulation: [
    [
      "Virtual Laboratory",
      FlaskConical,
      "Create and control a seeded simulation",
    ],
    ["Fault Injection", Zap, "Change simulated environment inputs"],
    ["What-if Analysis", Split, "Compare alternative capacity estimates"],
  ],
  Administration: [
    [
      "Device Registration",
      MonitorCheck,
      "Pair, approve or revoke real computers",
    ],
    ["Approved Packages", Boxes, "Review pinned Python packages"],
    ["Practical Templates", BookOpen, "Explore built-in exercises"],
    ["Settings", Settings, "Adjust assistance rules and sign out"],
  ],
};
export const tools = Object.values(sections).flat();
export const slug = (s: string) => "/" + s.toLowerCase().replaceAll(" ", "-");
export const dash = "Faculty Dashboard";

// Each route belongs to one workspace. The first page is its landing page.
export const workspaces = [
  ["Dashboard", [dash, "Session Reports", "Activity History", "All Tools"]],
  [
    "Computers",
    [
      "Computer Monitoring",
      "Computer Map",
      "Device Registration",
      "Seat Allocation",
    ],
  ],
  [
    "Software & files",
    [
      "Software Distribution",
      "File Distribution",
      "Environment Replication",
      "Dependency Analysis",
      "Environment Rollback",
      "Approved Packages",
    ],
  ],
  [
    "Practicals",
    [
      "Practical Validation",
      "Coding Errors",
      "Fault Diagnosis",
      "Common Incidents",
      "Repair Planner",
      "Output Verification",
      "Practical Templates",
    ],
  ],
  [
    "Students",
    [
      "Student Assistance",
      "Workspace Preview",
      "Workspace Rescue",
      "Submission Management",
      "Teaching Insights",
    ],
  ],
  [
    "Simulation",
    ["Virtual Laboratory", "Expo Demo", "Fault Injection", "What-if Analysis"],
  ],
  ["Settings", ["Settings"]],
] as [string, string[]][];
