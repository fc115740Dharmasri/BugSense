import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import { apiRequest, getAuthToken } from "../api/client";

const ProjectsContext = createContext(null);

function generateNextProjectId(projects) {
  let maxNum = 0;
  for (const project of projects) {
    const match = String(project.id || project.project_code || "").match(
      /(\d+)$/
    );
    if (match) {
      const num = parseInt(match[1], 10);
      if (num > maxNum) maxNum = num;
    }
  }
  return `PRJ-${String(maxNum + 1).padStart(3, "0")}`;
}

export function ProjectsProvider({ children }) {
  const [projects, setProjects] = useState([]);
  const [categories, setCategories] = useState([]);
  const [categoriesLoading, setCategoriesLoading] = useState(true);
  const [categoriesError, setCategoriesError] = useState("");
  const [loading, setLoading] = useState(false);

  const refreshCategories = useCallback(async () => {
    setCategoriesLoading(true);
    setCategoriesError("");
    try {
      const data = await apiRequest("/api/categories", { auth: false });
      setCategories(Array.isArray(data) ? data : []);
    } catch (err) {
      setCategories([]);
      setCategoriesError(err.message || "Unable to load project categories.");
    } finally {
      setCategoriesLoading(false);
    }
  }, []);

  const refreshProjects = useCallback(async () => {
    if (!getAuthToken()) {
      setProjects([]);
      return [];
    }
    setLoading(true);
    try {
      const data = await apiRequest("/api/projects");
      const list = Array.isArray(data) ? data : [];
      setProjects(list);
      return list;
    } catch {
      return [];
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => {
      refreshCategories();
      refreshProjects();
    }, 0);
    const handleAccountChange = () => {
      refreshProjects();
    };
    window.addEventListener("bugsenseAccountUpdated", handleAccountChange);
    return () => {
      clearTimeout(timer);
      window.removeEventListener("bugsenseAccountUpdated", handleAccountChange);
    };
  }, [refreshCategories, refreshProjects]);

  const categoryNames = useMemo(
    () => categories.map((c) => c.name),
    [categories]
  );

  const summaryOnlyCategories = useMemo(
    () => categories.filter((c) => c.has_descriptions === false).map((c) => c.name),
    [categories]
  );

  const nextProjectId = useMemo(
    () => generateNextProjectId(projects),
    [projects]
  );

  const addProject = useCallback(async ({ name, category, description }) => {
    const trimmedName = String(name || "").trim();
    const trimmedCategory = String(category || "").trim();

    if (!trimmedName) {
      return { error: "Please enter a project name." };
    }
    if (!trimmedCategory) {
      return { error: "Please select a project category." };
    }

    try {
      const created = await apiRequest("/api/projects", {
        method: "POST",
        body: {
          project_name: trimmedName,
          category: trimmedCategory,
          description: description !== undefined ? String(description).trim() || null : null,
        },
      });
      setProjects((prev) => [...prev, created]);
      return { project: created };
    } catch (err) {
      return { error: err.message || "Failed to create project." };
    }
  }, []);

  const updateProject = useCallback(async (projectId, { name, description }) => {
    const trimmedName = String(name || "").trim();
    if (!trimmedName) {
      return { error: "Please enter a project name." };
    }
    try {
      const updated = await apiRequest(`/api/projects/${projectId}`, {
        method: "PATCH",
        body: {
          project_name: trimmedName,
          description: description !== undefined ? String(description).trim() || null : null,
        },
      });
      setProjects((prev) =>
        prev.map((p) =>
          Number(p.project_id) === Number(projectId) ? updated : p
        )
      );
      return { project: updated };
    } catch (err) {
      return { error: err.message || "Failed to update project." };
    }
  }, []);

  const deleteProject = useCallback(async (projectId) => {
    try {
      await apiRequest(`/api/projects/${projectId}`, { method: "DELETE" });
      setProjects((prev) =>
        prev.filter((p) => Number(p.project_id) !== Number(projectId))
      );
      return { ok: true };
    } catch (err) {
      return { error: err.message || "Failed to delete project." };
    }
  }, []);

  const value = useMemo(
    () => ({
      projects,
      categories,
      categoryNames,
      summaryOnlyCategories,
      categoriesLoading,
      categoriesError,
      loading,
      nextProjectId,
      refreshCategories,
      refreshProjects,
      addProject,
      updateProject,
      deleteProject,
    }),
    [
      projects,
      categories,
      categoryNames,
      summaryOnlyCategories,
      categoriesLoading,
      categoriesError,
      loading,
      nextProjectId,
      refreshCategories,
      refreshProjects,
      addProject,
      updateProject,
      deleteProject,
    ]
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
