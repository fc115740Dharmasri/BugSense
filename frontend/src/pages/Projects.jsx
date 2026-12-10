import React from "react";
import { useNavigate } from "react-router-dom";
import {
  FolderKanban,
  Globe,
  Smartphone,
  Monitor,
  ArrowRight,
} from "lucide-react";
import "../styles/Style.css";

const projects = [
  {
    name: "Web Application",
    description: "Report and manage bugs related to the web application.",
    reports: 12,
    icon: Globe,
    color: "purple",
  },
  {
    name: "Mobile Application",
    description: "Track and analyse mobile application issues.",
    reports: 7,
    icon: Smartphone,
    color: "blue",
  },
  {
    name: "Admin Dashboard",
    description: "Manage and identify issues in the admin dashboard.",
    reports: 5,
    icon: Monitor,
    color: "green",
  },
];

function Projects() {
  const navigate = useNavigate();

  return (
    <div>
      <div className="page-heading">
        <div>
          <h1>Projects</h1>
          <p>Select a project to submit a bug report.</p>
        </div>
      </div>

      <div className="projects-grid">
        {projects.map((project) => {
          const Icon = project.icon;

          return (
            <div className="project-card" key={project.name}>
              <div className={`project-icon ${project.color}`}>
                <Icon size={24} />
              </div>

              <h3>{project.name}</h3>
              <p>{project.description}</p>

              <div className="project-meta">
                <FolderKanban size={15} /> {project.reports} reports
              </div>

              <button
                className="project-select-button"
                onClick={() =>
                  navigate("/new-report", {
                    state: { projectName: project.name },
                  })
                }
              >
                Select Project <ArrowRight size={15} />
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default Projects;