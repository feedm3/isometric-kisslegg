import { useEffect, useRef, useState } from "react";

export function useLocation(show: (point: number[] | null) => void) {
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState("");
  const request = useRef(0);
  useEffect(
    () => () => {
      request.current++;
    },
    [],
  );
  useEffect(() => {
    if (!message || pending) return;
    const timeout = window.setTimeout(() => setMessage(""), 6000);
    return () => window.clearTimeout(timeout);
  }, [message, pending]);

  function locate() {
    if (!navigator.geolocation) {
      setMessage("Dieser Browser unterstützt die Standortabfrage hier nicht.");
      return;
    }
    const id = ++request.current;
    const finish = (text: string) => {
      if (request.current !== id) return;
      setMessage(text);
      setPending(false);
    };
    setPending(true);
    setMessage("Standort wird ermittelt …");
    navigator.geolocation.getCurrentPosition(
      async ({ coords }) => {
        if (request.current !== id) return;
        try {
          const { locationPixel } = await import("../lib/location");
          const point = await locationPixel(coords.longitude, coords.latitude);
          if (request.current !== id) return;
          show(point);
          finish(
            point
              ? "Dein ungefährer Standort ist markiert."
              : "Dein Standort liegt außerhalb dieser Karte.",
          );
        } catch {
          finish("Standort konnte nicht angezeigt werden. Bitte erneut versuchen.");
        }
      },
      (error) => {
        if (error.code === 1) finish("Standortzugriff wurde nicht erlaubt.");
        else if (error.code === 3) finish("Die Standortabfrage hat zu lange gedauert.");
        else finish("Dein Standort ist gerade nicht verfügbar.");
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 },
    );
  }

  return { locate, message, pending };
}
