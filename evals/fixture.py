"""Deterministic fixture project for the omp-fe-sdlc evals.

`build(root)` writes a small front-end project that follows the plugin's reference
stack: an Effect Machine statechart, its React component, a Storybook story, a model
test and the scripts a project of this shape has. Content is fixed: no clock, no
randomness, no environment. Two builds produce identical bytes.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

FILES: dict[str, str] = {
    "package.json": """{
  "name": "greeting-fixture",
  "version": "0.0.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vp dev",
    "check": "vp check",
    "test": "vp test",
    "build": "vp build"
  },
  "dependencies": {
    "@stylexjs/stylex": "^0.17.0",
    "@typeonce/effect-machine": "^0.48.0",
    "@typeonce/effect-machine-react": "^0.48.0",
    "@ui-sdk/react": "^0.1.0",
    "effect": "^4.2.1",
    "react": "^19.0.0",
    "react-dom": "^19.0.0"
  },
  "devDependencies": {
    "@storybook/react-vite": "^11.0.0",
    "@vitest/browser": "^4.0.0",
    "vitest": "^4.0.0"
  }
}
""",
    "GLOSSARY.md": """# Glossary

- **Greeting** — the user-facing card that accepts a name and renders a message.
- **Greeting flow** — the sequence Idle -> Loading -> Loaded -> Failed in the greeting machine.
- **Checkpoint** — a named state the visual coverage gate expects to reach.
""",
    "vitest.config.ts": """import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    projects: [
      { test: { name: "unit", include: ["src/**/*.test.ts"] } },
      { test: { name: "storybook", include: ["src/**/*.stories.tsx"] } },
      { test: { name: "visual", include: ["src/**/*.visual.ts"] } },
    ],
  },
});
""",
    "src/format.ts": """export function greet(name: string): string {
  return `Hello, ${name}`;
}
""",
    "src/greeting-machine.ts": """import { Schema } from "effect";
import { Machine } from "@typeonce/effect-machine";

export const State = Schema.Union(
  Schema.TaggedStruct("Idle", {}),
  Schema.TaggedStruct("Loading", { name: Schema.String }),
  Schema.TaggedStruct("Loaded", { message: Schema.String }),
  Schema.TaggedStruct("Failed", { reason: Schema.String }),
);

export const Event = Schema.Union(
  Schema.TaggedStruct("Submit", { name: Schema.String }),
  Schema.TaggedStruct("Loaded", { message: Schema.String }),
  Schema.TaggedStruct("Failed", { reason: Schema.String }),
  Schema.TaggedStruct("Reset", {}),
);

export const greetingMachine = Machine.make({
  initial: State.cases.Idle.make({}),
  states: State,
  events: Event,
});
""",
    "src/Greeting.tsx": """import * as React from "react";
import { useAtom } from "@effect/atom-react";
import { greetingMachine } from "./greeting-machine";

export function Greeting() {
  const [state, dispatch] = useAtom(greetingMachine.atom);
  const [name, setName] = React.useState("");
  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        dispatch({ _tag: "Submit", name });
      }}
    >
      <input aria-label="Name" value={name} onChange={(event) => setName(event.target.value)} />
      <button type="submit">Greet</button>
      {state._tag === "Loaded" ? <p role="status">{state.message}</p> : null}
    </form>
  );
}
""",
    "src/Greeting.stories.tsx": """import type { Meta, StoryObj } from "@storybook/react-vite";
import { Greeting } from "./Greeting";

export default {
  title: "Greeting",
  component: Greeting,
} satisfies Meta<typeof Greeting>;

export const Idle: StoryObj<typeof Greeting> = {};
""",
    "src/greeting-machine.test.ts": """import { describe, expect, it } from "vitest";
import { MachineTest } from "@typeonce/effect-machine/testing";
import { greetingMachine } from "./greeting-machine";

describe("greetingMachine", () => {
  it("moves from Idle to Loading on Submit", () => {
    const test = MachineTest.make(greetingMachine);
    test.start();
    test.send({ _tag: "Submit", name: "Ada" });
    expect(test.state._tag).toBe("Loading");
  });
});
""",
}


def build(root: str | Path) -> Path:
    """Write the fixture under `root` and return the root path."""
    root_path = Path(root)
    for relative, content in FILES.items():
        path = root_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return root_path


def digest() -> str:
    """Stable SHA-256 over every fixture file path and content."""
    hasher = hashlib.sha256()
    for relative in sorted(FILES):
        hasher.update(relative.encode("utf-8"))
        hasher.update(b"\0")
        hasher.update(FILES[relative].encode("utf-8"))
        hasher.update(b"\0")
    return hasher.hexdigest()
