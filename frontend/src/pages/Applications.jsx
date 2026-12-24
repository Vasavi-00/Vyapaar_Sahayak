import Sidebar from "../components/Sidebar";
import Header from "../components/Header";

function Applications() {
  return (
    <div className="dashboard-layout">
      <Sidebar />

      <main className="dashboard-main">
        <Header title="My Applications" />

        <div className="empty-state">
          <h2>No applications yet</h2>
          <p>
            Your registration journeys and saved application
            progress will appear here.
          </p>
        </div>
      </main>
    </div>
  );
}

export default Applications;