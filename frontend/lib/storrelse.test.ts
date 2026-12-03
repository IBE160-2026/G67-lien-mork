import { describe, expect, it } from "vitest";
import { visStorrelse } from "./storrelse";

describe("visStorrelse", () => {
  it("viser kB under 1023,5 kB og MB fra og med", () => {
    expect(visStorrelse(10)).toBe("1 kB");
    expect(visStorrelse(84 * 1024)).toBe("84 kB");
    expect(visStorrelse(1023.5 * 1024 - 1)).toBe("1023 kB");
    expect(visStorrelse(1023.5 * 1024)).toBe("1 MB");
    expect(visStorrelse(1.2 * 1024 * 1024)).toBe("1,2 MB");
    expect(visStorrelse(5 * 1024 * 1024)).toBe("5 MB");
  });
});
