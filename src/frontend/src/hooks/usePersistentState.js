import { useEffect, useState } from "react";
import { loadJSON, saveJSON } from "../utils/format";

/** useState que se guarda solo en LocalStorage (falla en silencio si está bloqueado). */
export default function usePersistentState(key, initialValue) {
  const [value, setValue] = useState(() => {
    const saved = loadJSON(key, undefined);
    return saved === undefined ? (typeof initialValue === "function" ? initialValue() : initialValue) : saved;
  });
  useEffect(() => saveJSON(key, value), [key, value]);
  return [value, setValue];
}
