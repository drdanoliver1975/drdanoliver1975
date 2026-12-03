import { Link } from 'react-router-dom';

const services = [
  {
    title: 'Microsoft cloud consulting',
    text: 'Architecture, set-up and governance for Azure and Microsoft 365 environments.',
  },
  {
    title: 'Dynamics 365 and Power Platform',
    text: 'Functional and solution design for customer engagement, finance and operations, and low-code apps.',
  },
  {
    title: 'Software delivery',
    text: 'Engineering support for developers and DevOps teams building on Azure.',
  },
  {
    title: 'Skills and capability',
    text: 'Training plans for teams, delivered through our courses and certification workshops.',
  },
];

export default function Services() {
  return (
    <section className="container section">
      <h1>Services</h1>
      <p className="lead">
        We work with UAE organisations that are adopting or extending Microsoft
        technology, from first design through to the skills their teams need to run it.
      </p>
      <div className="cards">
        {services.map((s) => (
          <article className="card" key={s.title}>
            <h3>{s.title}</h3>
            <p>{s.text}</p>
          </article>
        ))}
      </div>
      <p className="section-cta">
        Looking for training for your team? <Link to="/courses">See our courses</Link>.
      </p>
    </section>
  );
}
