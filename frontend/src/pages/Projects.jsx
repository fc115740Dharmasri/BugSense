import { useNavigate } from "react-router-dom";
import {
  FolderKanban,
  Bug,
  Code,
  Server,
  Layers,
  Monitor,
  Globe,
  Smartphone,
  ArrowRight,
  RefreshCw,
} from "lucide-react";
import { useProjects } from "../context/ProjectsContext";
import "../styles/Style.css";

const CATEGORY_ICONS = {
  firefox: Bug,
  vscode: Code,
  apache: Server,
  eclipse: Layers,
  kde: Monitor,
  chromium: Globe,
  firefox_android: Smartphone,
};

function Projects() {
  const navigate = useNavigate();
  const {
    categories,
    categoriesLoading,
    categoriesError,
    refreshCategories,
  } = useProjects();

  return (
    <div className="projects-page">

      <div className="page-heading">
        <div>
          <h1>Project Categories</h1>
          <p>
            Select a project category to submit and detect duplicate bug reports.
          </p>
        </div>
      </div>

      {categoriesError && (
        <div className="reports-table-card" style={{ padding: 20, marginBottom: 20 }}>
          <div className="error-message" style={{ marginBottom: 12 }}>
            {categoriesError}
          </div>
          <button
            type="button"
            className="primary-button"
            onClick={refreshCategories}
          >
            <RefreshCw size={15} />
            Retry Loading Categories
          </button>
        </div>
      )}

      {categoriesLoading && categories.length === 0 ? (
        <div className="reports-table-card">
          <div className="empty-state">Loading project categories...</div>
        </div>
      ) : categories.length === 0 && !categoriesError ? (
        <div className="reports-table-card">
          <div className="empty-state">No project categories available.</div>
        </div>
      ) : (
        <div className="projects-grid">
          {categories.map((project) => {
            const Icon = CATEGORY_ICONS[project.key] || Layers;

            return (
              <div className="project-card" key={project.key}>

                <div className={`project-icon ${project.color || "purple"}`}>
                  <Icon size={25} />
                </div>

                <h3>{project.name}</h3>

                <p>{project.description}</p>

                <div className="project-meta">
                  <FolderKanban size={15} />
                  <span>{Number(project.reports || 0).toLocaleString()} reports</span>
                </div>

                <div className="project-card-actions">
                  <button
                    type="button"
                    className="project-select-button"
                    onClick={() =>
                      navigate("/new-report", {
                        state: { projectName: project.name },
                      })
                    }
                  >
                    Select Category
                    <ArrowRight size={15} />
                  </button>

                  <button
                    type="button"
                    className="project-select-button"
                    onClick={() =>
                      navigate(
                        `/reports?category=${encodeURIComponent(project.name)}`,
                        {
                          state: { selectedCategory: project.name },
                        }
                      )
                    }
                  >
                    View Reports
                    <ArrowRight size={15} />
                  </button>
                </div>

              </div>
            );
          })}
        </div>
      )}

    </div>
  );
}

export default Projects;
