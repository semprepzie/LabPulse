from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Mode = Literal["real", "sim"]
Practical = Literal["python", "pandas", "sqlite", "c", "java", "cpp", "javascript"]
Short = Annotated[str, StringConstraints(max_length=100)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Login(Strict):
    password: str = Field(max_length=72)


class Pair(Strict):
    code: Short
    installation: str = Field(min_length=20, max_length=80)


class Metrics(Strict):
    cpu: float = Field(ge=0, le=100)
    ram: float = Field(ge=0, le=100)
    free: float = Field(ge=0)
    available: float = Field(ge=0)
    uptime: int = Field(ge=0)
    disk: float = Field(ge=0, le=100)

    cores: int = Field(default=0, ge=0)
    memory: float = Field(default=0, ge=0)
    rx: float = Field(default=0, ge=0)
    tx: float = Field(default=0, ge=0)


class AppUsage(Strict):
    name: Short
    instances: int = Field(ge=1)
    mb: int = Field(ge=0)


EnvironmentKey = Literal[
    "PATH",
    "JAVA_HOME",
    "GOPATH",
    "GOROOT",
    "VIRTUAL_ENV",
    "DOTNET_ROOT",
    "NODE_PATH",
    "ANDROID_HOME",
    "RUSTUP_HOME",
    "CARGO_HOME",
    "PYTHONPATH",
]


class EditorTab(Strict):
    name: str = Field(min_length=1, max_length=100, pattern=r"^[^/\\:\x00-\x1f]+$")
    active: bool
    errors: int = Field(ge=0, le=10000)
    line: int = Field(ge=0, le=10000000)
    issue: Literal[
        "",
        "Syntax error",
        "Missing dependency",
        "Unknown name",
        "Type mismatch",
        "Editor error",
        "Undefined reference",
    ]


class Beat(Strict):
    auto_setup: bool = False
    editor: list[EditorTab] | None = Field(default=None, max_length=64)
    browser: (
        list[
            Literal[
                "MDN",
                "Python Docs",
                "Microsoft Learn",
                "Node.js",
                "Java Docs",
                "Go Docs",
                "Rust Docs",
                "W3Schools",
                "VS Code Docs",
                "Stack Overflow",
                "Other tab",
            ]
        ]
        | None
    ) = Field(default=None, max_length=100)
    environment: (
        dict[EnvironmentKey, Literal["Set", "Ready", "Invalid", "Missing"]] | None
    ) = None
    apps: list[AppUsage] | None = Field(default=None, max_length=30)
    allows_install: bool | None = None
    scanned: float = Field(default=0, ge=0)
    busy: Short = ""
    seq: int = Field(gt=0, lt=2**62)
    metrics: Metrics
    caps: dict[Short, Short] = Field(max_length=160)


class Stage(Strict):
    name: Short
    state: Literal["PASS", "FAIL", "SKIPPED"]
    evidence: str = Field(max_length=1300)


class Result(Strict):
    id: Short
    ok: bool
    detail: str = Field(max_length=1500)
    stages: list[Stage] = Field(default_factory=list, max_length=15)
    ms: int = Field(default=0, ge=0)


class Run(Strict):
    error: Short
    output: str = Field(max_length=2000)
    message: str = Field(max_length=350)
    line: int | None = None
    ms: float
    hash: Short


class Student(Strict):
    session: float | None = None
    practical: Practical
    kind: Literal["help", "run", "checkpoint", "submit", "share", "stop"]
    text: str = Field(default="", max_length=4000)
    run: Run | None = None


class Attachment(Strict):
    name: str = Field(min_length=1, max_length=160)
    content: str = Field(max_length=683000)


class Action(Strict):
    files: list[Attachment] = Field(default_factory=list, max_length=50)
    mode: Mode
    action: Literal[
        "approve",
        "remove",
        "select",
        "check",
        "install",
        "reinstall",
        "bundle",
        "app_install",
        "app_update",
        "app_remove",
        "scan",
        "deliver",
        "help",
        "review",
        "allocate",
        "archive",
        "new_session",
        "inject",
        "reset",
        "pause",
        "resume",
        "speed",
        "repair",
        "restore",
        "confirm",
        "settings",
        "broadcast",
        "rollback",
    ]
    ids: list[Short] = Field(default_factory=list, max_length=100)
    value: Short = ""
    count: int = Field(default=10, ge=1, le=100)
    seed: int = Field(default=42, ge=0, le=1000000)
    scenario: int = Field(default=0, ge=0, le=8)
    requests: dict[Short, Practical] = Field(default_factory=dict, max_length=100)
    content: str = Field(default="", max_length=683000)
    confirmed: bool = False
    automatic: bool = False


class LabRun(Strict):
    category: Literal[
        "",
        "NameError",
        "ReferenceError",
        "TypeError",
        "SyntaxError",
        "ModuleNotFoundError",
        "ImportError",
        "ValueError",
        "IndexError",
        "ZeroDivisionError",
        "IndentationError",
        "Runtime error",
        "Runtime unavailable",
        "Timeout",
    ] = ""
    source: Literal["VS Code", "Student"]
    name: Short
    status: Literal["Running", "Passed", "Failed", "Review", "Clear"]
    code: str = Field(default="", max_length=32000)
    error: str = Field(default="", max_length=16000)
