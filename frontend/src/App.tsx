import { useEffect, useState } from "react";
import { Shell } from "./components/Shell";
import { Batch } from "./pages/Batch";
import { Entities } from "./pages/Entities";
import { ExportPage } from "./pages/ExportPage";
import { Problems } from "./pages/Problems";
import { Projects } from "./pages/Projects";
import { Restore } from "./pages/Restore";

// Hash routes: #/ (projects), #/p/<id>/<section>
export type Route = { project: string | null; section: string };

function parse(hash: string): Route {
  const [, p, id, section] = hash.replace(/^#/, "").split("/");
  return p === "p" && id ? { project: id, section: section || "lot" } : { project: null, section: "projects" };
}

export function go(project: string | null, section = "lot") {
  window.location.hash = project ? `#/p/${project}/${section}` : "#/";
}

export function App() {
  const [route, setRoute] = useState(() => parse(window.location.hash));
  useEffect(() => {
    const on = () => setRoute(parse(window.location.hash));
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  const pid = route.project;
  return (
    <Shell route={route}>
      {!pid && <Projects />}
      {pid && route.section === "lot" && <Batch pid={pid} />}
      {pid && route.section === "problemes" && <Problems pid={pid} />}
      {pid && route.section === "entites" && <Entities pid={pid} />}
      {pid && route.section === "export" && <ExportPage pid={pid} />}
      {pid && route.section === "restauration" && <Restore pid={pid} />}
    </Shell>
  );
}
