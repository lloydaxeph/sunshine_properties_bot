import React from "react";
import ReactDOM from "react-dom/client";

import App from "./App";
import { ASSISTANT_NAME, COMPANY_NAME } from "./config/assistant";
import "./index.css";

document.title = `${COMPANY_NAME} - Chat with ${ASSISTANT_NAME}`;

const rootElement = document.getElementById("root");
if (!rootElement) {
  throw new Error("Root element not found");
}

ReactDOM.createRoot(rootElement).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
