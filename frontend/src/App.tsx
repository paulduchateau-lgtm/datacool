import { useEffect, useState } from "react";
import { Shell } from "./components/Shell";
import { Batch } from "./pages/Batch";
import { Data } from "./pages/Data";
import { Files } from "./pages/Files";
import { Entities } from "./pages/Entities";
import { ExportPage } from "./pages/ExportPage";
import { Problems } from "./pages/Problems";
import { Projects } from "./pages/Projects";
import { Restore } from "./pages/Restore";

// Hash routes: #/ (projects), #/p/<id>/<section>
export type Route = { project: string | null; section: string };

function parse(hash: string): Route {
  const [, p, id, section] = hash.replace(/^#/, "").split("/");
  return p === "p" && id ? { project: id, section: section || "fichiers" } : { project: null, section: "projects" };
}

export function go(project: string | null, section = "fichiers") {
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
  // key={pid}: a page is rebuilt from scratch when the project changes, so no
  // state (errors, lists) leaks from one project to another.
  return (
    <Shell route={route}>
      {!pid && <Projects />}
      {pid && route.section === "fichiers" && <Files key={pid} pid={pid} />}
      {pid && route.section === "lot" && <Batch key={pid} pid={pid} />}
      {pid && route.section === "problemes" && <Problems key={pid} pid={pid} />}
      {pid && route.section === "entites" && <Entities key={pid} pid={pid} />}
      {pid && route.section === "donnees" && <Data key={pid} pid={pid} />}
      {pid && route.section === "export" && <ExportPage key={pid} pid={pid} />}
      {pid && route.section === "restauration" && <Restore key={pid} pid={pid} />}
    </Shell>
  );
}
