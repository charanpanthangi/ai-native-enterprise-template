import assert from "node:assert/strict";
import test from "node:test";
import { identity } from "../dist/identity.js";

test("identity preserves its input", () => {
    assert.equal(identity("starter"), "starter");
});
