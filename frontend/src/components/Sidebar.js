import React from 'react';
import { NavLink } from 'react-router-dom';
import { FiHome, FiUpload, FiMessageSquare, FiCode, FiGitBranch, FiMenu, FiCpu } from 'react-icons/fi';
import './Sidebar.css';

const navItems = [
  { path: '/', icon: FiHome, label: 'Dashboard' },
  { path: '/upload', icon: FiUpload, label: 'Upload Pipeline' },
  { path: '/chat', icon: FiMessageSquare, label: 'Chat' },
  { path: '/codegen', icon: FiCode, label: 'Code Generator' },
  { path: '/compare', icon: FiGitBranch, label: 'Compare' },
];

function Sidebar({ isOpen, toggle }) {
  return (
    <aside className={`sidebar ${isOpen ? 'open' : 'collapsed'}`}>
      <div className="sidebar-header">
        <div className="logo">
          <FiCpu className="logo-icon" />
          {isOpen && <span className="logo-text">DE Copilot</span>}
        </div>
        <button className="toggle-btn" onClick={toggle}>
          <FiMenu />
        </button>
      </div>

      <nav className="sidebar-nav">
        {navItems.map(({ path, icon: Icon, label }) => (
          <NavLink
            key={path}
            to={path}
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
            end={path === '/'}
          >
            <Icon className="nav-icon" />
            {isOpen && <span className="nav-label">{label}</span>}
          </NavLink>
        ))}
      </nav>

      <div className="sidebar-footer">
        {isOpen && (
          <div className="version-info">
            <span>v1.0.0</span>
            <span className="text-muted">AI-Powered</span>
          </div>
        )}
      </div>
    </aside>
  );
}

export default Sidebar;
