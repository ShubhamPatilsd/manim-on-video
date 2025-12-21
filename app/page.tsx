"use client";

import { useEffect, useRef, useState } from "react";
import mermaid from "mermaid";

// Example Mermaid diagram - you can customize this
const defaultDiagram = `graph TD
    A[Hand Tracking] --> B[Detect Fingers]
    B --> C[Process Gestures]
    C --> D[Display Overlay]
    
    style A fill:#f9f,stroke:#333,stroke-width:2px
    style D fill:#bbf,stroke:#333,stroke-width:2px`;

export default function Home() {
  const videoRef = useRef<HTMLVideoElement>(null);
  const mermaidRef = useRef<HTMLDivElement>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [stream, setStream] = useState<MediaStream | null>(null);

  useEffect(() => {
    let mediaStream: MediaStream | null = null;

    async function startVideoStream() {
      try {
        setIsLoading(true);
        setError(null);

        // Request access to user's camera
        mediaStream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: "user" },
          audio: false,
        });

        setStream(mediaStream);
      } catch (err) {
        console.error("Error accessing camera:", err);
        setError(
          err instanceof Error
            ? err.message
            : "Failed to access camera. Please ensure camera permissions are granted."
        );
        setIsLoading(false);
      }
    }

    startVideoStream();

    // Cleanup: stop the stream when component unmounts
    return () => {
      if (mediaStream) {
        mediaStream.getTracks().forEach((track) => track.stop());
      }
    };
  }, []);

  // Initialize Mermaid
  useEffect(() => {
    mermaid.initialize({
      startOnLoad: false,
      theme: "dark",
      themeVariables: {
        primaryColor: "#ff6b9d",
        primaryTextColor: "#fff",
        primaryBorderColor: "#ff6b9d",
        lineColor: "#fff",
        secondaryColor: "#4a90e2",
        tertiaryColor: "#2c3e50",
        background: "transparent",
      },
    });
  }, []);

  // Render Mermaid diagram
  useEffect(() => {
    if (mermaidRef.current && !isLoading && !error) {
      const id = "mermaid-diagram";
      mermaidRef.current.innerHTML = "";

      mermaid
        .render(id, defaultDiagram)
        .then((result) => {
          if (mermaidRef.current) {
            mermaidRef.current.innerHTML = result.svg;
            // Ensure SVG has transparent background
            const svg = mermaidRef.current.querySelector("svg");
            if (svg) {
              svg.style.backgroundColor = "transparent";
              svg.style.background = "transparent";
            }
          }
        })
        .catch((err) => {
          console.error("Error rendering Mermaid diagram:", err);
        });
    }
  }, [isLoading, error]);

  // Handle attaching stream to video element
  useEffect(() => {
    if (stream && videoRef.current) {
      const video = videoRef.current;
      video.srcObject = stream;

      const handleCanPlay = () => {
        setIsLoading(false);
      };

      video.addEventListener("canplay", handleCanPlay);

      // Fallback: if canplay doesn't fire, set loading to false after a short delay
      const timeout = setTimeout(() => {
        setIsLoading(false);
      }, 1000);

      return () => {
        video.removeEventListener("canplay", handleCanPlay);
        clearTimeout(timeout);
      };
    }
  }, [stream]);

  return (
    <div className="fixed inset-0 m-0 h-screen w-screen overflow-hidden bg-black p-0">
      <video
        ref={videoRef}
        autoPlay
        playsInline
        muted
        className={`h-full w-full object-cover ${
          isLoading || error ? "hidden" : ""
        }`}
      />

      {/* Mermaid Diagram Overlay */}
      {!isLoading && !error && (
        <div className="pointer-events-none fixed bottom-8 right-8 z-10 max-w-md">
          <div
            ref={mermaidRef}
            className="[&_svg]:bg-transparent [&_svg_path]:fill-current [&_svg_text]:fill-white"
            style={{ backgroundColor: "transparent" }}
          />
        </div>
      )}

      {isLoading && (
        <div className="fixed inset-0 flex items-center justify-center">
          <p className="text-white">Loading camera...</p>
        </div>
      )}

      {error && (
        <div className="fixed inset-0 flex flex-col items-center justify-center p-8">
          <p className="mb-4 text-red-400">{error}</p>
          <button
            onClick={() => window.location.reload()}
            className="rounded-full bg-white px-6 py-2 text-black transition-colors hover:bg-gray-200"
          >
            Retry
          </button>
        </div>
      )}
    </div>
  );
}
