import Sidebar from "../components/Sidebar";
import Header from "../components/Header";

function GovernmentServices() {
  const services = [
    {
      name: "Udyam Registration",
      description:
        "Understand the MSME registration process and eligibility.",
      status: "Available",
    },
    {
      name: "GST Registration",
      description:
        "Understand GST registration requirements and applicability.",
      status: "Coming soon",
    },
    {
      name: "FSSAI Registration",
      description:
        "Understand food business registration and licensing.",
      status: "Coming soon",
    },
    {
      name: "Shops and Establishments",
      description:
        "Understand the relevant state-level registration requirements.",
      status: "Coming soon",
    },
  ];

  return (
    <div className="dashboard-layout">
      <Sidebar />

      <main className="dashboard-main">
        <Header title="Government Services" />

        <div className="services-grid">
          {services.map((service) => (
            <div className="service-card" key={service.name}>
              <h3>{service.name}</h3>
              <p>{service.description}</p>
              <span>{service.status}</span>
            </div>
          ))}
        </div>
      </main>
    </div>
  );
}

export default GovernmentServices;