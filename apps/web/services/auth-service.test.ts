import { describe, expect, it } from "vitest";

import { ADMIN_TIER_ROLES, toFrontendRole } from "./auth-service";

describe("toFrontendRole", () => {
  it("maps student and teacher 1:1", () => {
    expect(toFrontendRole("student")).toBe("student");
    expect(toFrontendRole("teacher")).toBe("teacher");
  });

  it("maps administrator to admin", () => {
    expect(toFrontendRole("administrator")).toBe("admin");
  });

  it("maps super_administrator to its own distinct super_admin value (not collapsed into admin)", () => {
    expect(toFrontendRole("super_administrator")).toBe("super_admin");
  });
});

describe("ADMIN_TIER_ROLES", () => {
  it("includes both admin and super_admin, so admin-tier routes never accidentally exclude super admins", () => {
    expect(ADMIN_TIER_ROLES).toEqual(expect.arrayContaining(["admin", "super_admin"]));
  });
});
