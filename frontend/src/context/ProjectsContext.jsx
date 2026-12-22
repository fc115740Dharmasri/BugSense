import { createContext, useCallback, useContext, useMemo, useState } from "react";

const STORAGE_KEY = "bugsense_projects";

const INITIAL_PROJECTS = [
  { id: "PRJ-001", name: "Web Application", category: "Firefox" },
  { id: "PRJ-002", name: "Mobile Application", category: "Firefox for Android" },
  { id: "PRJ-003", name: "Admin Dashboard", category: "VS Code" },
];

// eslint-disable-next-line react-refresh/only-export-components
export const PROJECT_CATEGORIES = [
  "Firefox",
  "VS Code",
  "Apache",
  "Eclipse",
  "KDE",
  "Chromium",
  "Firefox for Android",
];

const ProjectsContext = createContext(null);

function loadInitialProjects() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return INITIAL_PROJECTS;
    const parsed = JSON.parse(raw);
    if (Array.isArray(parsed) && parsed.length > 0) {
      return parsed;
    }
    return INITIAL_PROJECTS;
  } catch {
    return INITIAL_PROJECTS;
  }
}

function generateNextProjectId(projects) {
  let maxNum = 0;
  for (const project of projects) {
    const match = String(project.id || "").match(/(\d+)$/);
    if (match) {
      const num = parseInt(match[1], 10);
      if (num > maxNum) maxNum = num;
    }
  }
  return `PRJ-${String(maxNum + 1).padStart(3, "0")}`;
}

export function ProjectsProvider({ children }) {
  const [projects, setProjects] = useState(loadInitialProjects);

  const nextProjectId = useMemo(
    () => generateNextProjectId(projects),
    [projects]
  );

  const addProject = useCallback(
    ({ name, category }) => {
      const trimmedName = String(name || "").trim();
      const trimmedCategory = String(category || "").trim();

      if (!trimmedName) {
        return { error: "Please enter a project name." };
      }
      if (!trimmedCategory) {
        return { error: "Please select a project category." };
      }
      const exists = projects.some(
        (p) => p.name.trim().toLowerCase() === trimmedName.toLowerCase()
      );
      if (exists) {
        return { error: `A project named "${trimmedName}" already exists.` };
      }

      const newProject = {
        id: generateNextProjectId(projects),
        name: trimmedName,
        category: trimmedCategory,
      };

      const updated = [...projects, newProject];
      setProjects(updated);
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
      } catch {
        // Ignore storage errors
      }
      return { project: newProject };
    },
    [projects]
  );

  const value = useMemo(
    () => ({ projects, nextProjectId, addProject }),
    [projects, nextProjectId, addProject]
  );

  return (
    <ProjectsContext.Provider value={value}>
      {children}
    </ProjectsContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useProjects() {
  const ctx = useContext(ProjectsContext);
  if (!ctx) {
    throw new Error("useProjects must be used inside a ProjectsProvider.");
  }
  return ctx;
}
