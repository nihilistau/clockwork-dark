/**
 * The ending's plate (v0.28.0 spec 8.6): the `gallery` art kind (v0.25.0 E7), keyed by the epilogue's
 * `gallery_key`, drawn in the story's own frame. Until a plate is painted, or with no key at all, the frame
 * draws the canon's `NO FEED`. The key is data for the fetch and is never printed.
 */
import React, { useEffect, useState } from "react";

import { fetchArtUrl } from "@core/api.js";

export default function EndingPlate({ ending }) {
  const [url, setUrl] = useState("");
  const key = ending?.gallery_key || "";
  useEffect(() => {
    let live = true;
    setUrl("");
    if (key) {
      fetchArtUrl(key, "gallery")
        .then((u) => live && setUrl(u || ""))
        .catch(() => {});
    }
    return () => {
      live = false;
    };
  }, [key]);

  return (
    <figure className={`nc-plate nc-ending__plate ${url ? "" : "is-dark"}`}>
      <span className="nc-plate__grid" aria-hidden="true" />
      <span className="nc-plate__glow" aria-hidden="true" />
      {url ? (
        <img className="nc-plate__img" src={url} alt="" loading="lazy" draggable="false" />
      ) : (
        <span className="nc-plate__none" aria-hidden="true">NO FEED</span>
      )}
      <span className="nc-plate__scan" aria-hidden="true" />
    </figure>
  );
}
