import { expect, test } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import Home from "./src/app/page";
test("renders project title", () =>
  expect(renderToStaticMarkup(Home())).toContain("DataCode"));
