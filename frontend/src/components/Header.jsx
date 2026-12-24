function Header({ title }) {
  return (
    <header className="dashboard-header">
      <div>
        <h2>{title}</h2>
        <p>Manage your business services in one place.</p>
      </div>
    </header>
  );
}

export default Header;