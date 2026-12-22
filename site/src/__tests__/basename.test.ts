import { describe, expect, it } from "vitest";
import { routerBasename } from "../lib/basename";

describe("routerBasename", () => {
  it("serves a relative build from the root instead of rendering nothing", () => {
    expect(routerBasename("./")).toBe("/");
    expect(routerBasename("/")).toBe("/");
    expect(routerBasename("/explorer/")).toBe("/explorer");
  });
});
