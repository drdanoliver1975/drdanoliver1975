import { Link } from 'react-router-dom';
import { company } from '../config/company.js';

export default function Home() {
  return (
    <>
      <section className="hero">
        <div className="container">
          <p className="eyebrow">Dubai, United Arab Emirates</p>
          <h1>People-led IT consultancy and training</h1>
          <p className="lead">
            {company.legalName} advises businesses in the UAE on Microsoft cloud and
            Dynamics 365 projects, and provides the training that goes with them.
          </p>
          <div className="actions">
            <Link to="/services" className="btn btn-primary">Our services</Link>
            <Link to="/courses" className="btn">Courses</Link>
          </div>
        </div>
      </section>
      <section className="container section">
        <h2>What we do</h2>
        <div className="cards">
          <article className="card">
            <h3>Consultancy</h3>
            <p>Practical IT advice for organisations adopting Microsoft cloud and Dynamics 365.</p>
          </article>
          <article className="card">
            <h3>Training</h3>
            <p>Microsoft-aligned courses and certification workshops, delivered by experienced practitioners.</p>
          </article>
          <article className="card">
            <h3>Community</h3>
            <p>Small groups where learners and practitioners share what works in real projects.</p>
          </article>
        </div>
      </section>
    </>
  );
}
