import { Link } from 'react-router-dom';
import { company } from '../config/company.js';

export default function Home() {
  return (
    <>
      <section className="hero">
        <div className="container">
          <p className="eyebrow">Dubai, United Arab Emirates</p>
          <h1>Consultancy for businesses growing in the UAE</h1>
          <p className="lead">
            {company.legalName} works with organisations on strategy, operations and
            market entry. [Placeholder copy: replace with approved wording from cotec.uk.]
          </p>
          <div className="actions">
            <Link to="/contact" className="btn btn-primary">Get in touch</Link>
            <Link to="/services" className="btn">Our services</Link>
          </div>
        </div>
      </section>
      <section className="container section">
        <h2>Why work with us</h2>
        <div className="cards">
          <article className="card"><h3>Local presence</h3><p>[Placeholder]</p></article>
          <article className="card"><h3>Practical advice</h3><p>[Placeholder]</p></article>
          <article className="card"><h3>Clear reporting</h3><p>[Placeholder]</p></article>
        </div>
      </section>
    </>
  );
}
