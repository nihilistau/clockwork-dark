/**
 * The ending's plate (v0.29.0 spec §8.5): the `gallery` art kind, keyed by the epilogue's `gallery_key`,
 * drawn in place of core's "Added to the gallery: <key>" line, so the key is data for the fetch and is never
 * printed. Until a plate is painted, or with no key at all, the door's frosted glass stands in.
 */
import React, { useEffect, useState } from "react";

import { fetchArtUrl } from "@core/api.js";

import { DoorMark } from "./Marks.jsx";

export default function EndingArt({ ending }) {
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
    <figure className={`lc-plate ${url ? "" : "is-glass"}`}>
      {url ? (
        <img className="lc-plate__img" src={url} alt="" loading="lazy" draggable="false" />
      ) : (
        <span className="lc-plate__glass" aria-hidden="true">
          <DoorMark size={96} />
        </span>
      )}
    </figure>
  );
}
