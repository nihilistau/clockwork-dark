// @vitest-environment jsdom
import React from "react";
import { describe, expect, it } from "vitest";
import Ending from "../src/core/screens/Ending.jsx";
import { mount as mountHost } from "./helpers/dom.js";

/** The brief's `mount(node)`: helpers/dom.js's host, rendered, with `container` for its element. */
function mount(node) {
  const view = mountHost();
  view.render(node);
  return { container: view.host, unmount: view.unmount };
}

const ending = {
  ending_id: "the_hearth_holds", title: "The Hearth Holds", card_m: "", card_g: "", echoes: [],
  time_line: "", gallery_key: "hearth", counterfactuals: ["Had you chosen to stay, the count would have reached stirring by day 9."],
  order: ["title", "counterfactuals", "gallery_unlock"],
};

describe("the ending's counterfactual lines", () => {
  it("draws them with no story", () => {
    const { container, unmount } = mount(<Ending ending={ending} story={null} />);
    expect(container.textContent).toContain("Had you chosen to stay");
    unmount();
  });

  it("draws them beside the flagship's plate", () => {
    const Plate = () => <div data-testid="plate">plate</div>;
    const { container, unmount } = mount(<Ending ending={ending} story={{ EndingArt: Plate }} />);
    expect(container.textContent).toContain("Had you chosen to stay");
    expect(container.querySelector('[data-testid="plate"]')).not.toBeNull();
    unmount();
  });

  it("draws nothing for an empty list", () => {
    const { container, unmount } = mount(<Ending ending={{ ...ending, counterfactuals: [] }} story={null} />);
    expect(container.querySelector(".finale__counterfactuals")).toBeNull();
    unmount();
  });
});
