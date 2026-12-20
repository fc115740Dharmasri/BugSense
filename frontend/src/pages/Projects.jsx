
import React from "react";
import { useNavigate } from "react-router-dom";
import {
  FolderKanban,
  Bug,
  Code,
  ArrowRight,
} from "lucide-react";

import "../styles/Style.css";

const projects = [
  {
    name: "Firefox",
    description:
      "Submit and detect duplicate bug reports related to the Mozilla Firefox browser.",
    reports: 0,
    icon: Bug,
    color: "purple",
  },
  {
    name: "VS Code",
    description:
      "Submit and detect duplicate bug reports related to Visual Studio Code.",
    reports: 0,
    icon: Code,
    color: "blue",
  },
];

function Projects() {
  const navigate = useNavigate();

  return (
    <div className="projects-page">

      <div className="page-heading">
        <div>
          <h1>Projects</h1>
          <p>
            Select a project to submit and detect duplicate bug reports.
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
                <span>{project.reports} reports</span>
              </div>

              <button
                className="project-select-button"
                onClick={() =>
                  navigate("/new-report", {
                    state: { projectName: project.name },
                  })
                }
              >
                Select Project
                <ArrowRight size={15} />
              </button>

            </div>
          );
        })}
      </div>

    </div>
  );
}

export default Projects;
