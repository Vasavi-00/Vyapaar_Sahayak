import { NavLink, useNavigate } from "react-router-dom";
import {
  LayoutDashboard,
  Mic,
  History,
  Building2,
  Landmark,
  ClipboardCheck,
  FileCheck2,
  FileText,
  Bell,
  Settings,
  Shield,
  LogOut,
} from "lucide-react";

function Sidebar() {
  const navigate = useNavigate();

  const handleLogout = () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    navigate("/login", { replace: true });
  };

  const menuItems = [
    {
      name: "Dashboard",
      path: "/dashboard",
      icon: LayoutDashboard,
    },
    {
      name: "AI Assistant",
      path: "/assistant",
      icon: Mic,
    },
    {
      name: "History",
      path: "/conversations",
      icon: History,
    },
    {
      name: "My Business",
      path: "/business-profile",
      icon: Building2,
    },
    {
      name: "Government Services",
      path: "/government-services",
      icon: Landmark,
    },
    {
      name: "Eligibility",
      path: "/eligibility",
      icon: ClipboardCheck,
    },
    {
      name: "Documents",
      path: "/documents",
      icon: FileCheck2,
    },
    {
      name: "My Applications",
      path: "/applications",
      icon: FileText,
    },
    {
      name: "Notifications",
      path: "/notifications",
      icon: Bell,
    },
    {
      name: "Settings",
      path: "/settings",
      icon: Settings,
    },
    {
      name: "Admin Panel",
      path: "/admin-dashboard",
      icon: Shield,
    },
  ];

  return (
    <aside className="sidebar">
      <div className="sidebar-logo">
        <h2>Vyapaar Sahayak</h2>
        <p>Your Business Assistant</p>
      </div>

      <nav className="sidebar-menu">
        {menuItems.map((item) => {
          const Icon = item.icon;

          return (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) =>
                isActive ? "menu-item active" : "menu-item"
              }
            >
              <Icon size={19} />
              <span>{item.name}</span>
            </NavLink>
          );
        })}
      </nav>

      <button
        type="button"
        className="logout-button"
        onClick={handleLogout}
        title="Logout"
        aria-label="Logout"
      >
        <LogOut size={19} />
        <span>Logout</span>
      </button>
    </aside>
  );
}

export default Sidebar;
