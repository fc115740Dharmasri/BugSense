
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
} from "lucide-react";

import "../styles/Style.css";

const projects = [
  {
    name: "Firefox",
    description:
      "Submit and detect duplicate bug reports related to the Mozilla Firefox browser.",
    reports: 24226,
    icon: Bug,
    color: "purple",
  },
  {
    name: "VS Code",
    description:
      "Submit and detect duplicate bug reports related to Visual Studio Code.",
    reports: 32575,
    icon: Code,
    color: "blue",
  },
  {
    name: "Apache",
    description:
      "Submit and detect duplicate bug reports related to Apache Software Foundation projects.",
    reports: 43988,
    icon: Server,
    color: "green",
  },
  {
    name: "Eclipse",
    description:
      "Submit and detect duplicate bug reports related to the Eclipse IDE and platform.",
    reports: 503063,
    icon: Layers,
    color: "purple",
  },
  {
    name: "KDE",
    description:
      "Submit and detect duplicate bug reports related to the KDE desktop and applications.",
    reports: 363780,
    icon: Monitor,
    color: "blue",
  },
  {
    name: "Chromium",
    description:
      "Submit and detect duplicate bug reports related to the Google Chrome / Chromium browser.",
    reports: 382911,
    icon: Globe,
    color: "green",
  },
  {
    name: "Firefox for Android",
    description:
      "Submit and detect duplicate bug reports related to Mozilla Firefox for Android.",
    reports: 24435,
    icon: Smartphone,
    color: "purple",
  },
];

function Projects() {
  const navigate = useNavigate();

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

      <div className="projects-grid">
        {projects.map((project) => {
          const Icon = project.icon;

          return (
            <div className="project-card" key={project.name}>

              <div className={`project-icon ${project.color}`}>
                <Icon size={25} />
              </div>

              <h3>{project.name}</h3>

              <p>{project.description}</p>

              <div className="project-meta">
                <FolderKanban size={15} />
                <span>{project.reports.toLocaleString()} reports</span>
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

    </div>
  );
}

export default Projects;
