import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import App from "./App.jsx";
import { TravelStoreProvider } from "./store/TravelStore.jsx";

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <TravelStoreProvider>
      <App />
    </TravelStoreProvider>
  </StrictMode>
);
