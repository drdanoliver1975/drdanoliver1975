import { Link } from 'react-router-dom';

// Courses are delivered by Cotec UK (Red Tulip Business Services Ltd), London.
const programmes = [
  {
    title: 'Microsoft Cloud Foundation Programmes',
    intro: 'Start or build a career in IT with hands-on Microsoft training.',
    courses: [
      'Azure Software Developer',
      'Azure DevOps Engineer',
      'Azure OpenAI Developer Programme',
      'Power Platform Functional Consultant',
      'Dynamics 365 Customer Engagement Functional Consultant',
      'Dynamics 365 Finance and Operations Functional Consultant',
    ],
  },
  {
    title: 'Microsoft Certification Workshops',
    intro: 'Focused preparation for Microsoft certification exams.',
    courses: [],
  },
  {
    title: 'Microsoft Architect Programmes',
    intro: 'Advanced programmes for experienced professionals moving into architecture roles.',
    courses: [
      'Azure Architect',
      'Dynamics 365 CRM Architect',
      'Microsoft Power Platform Solution Architect',
    ],
  },
];

export default function Courses() {
  return (
    <section className="container section">
      <h1>Courses</h1>
      <p className="lead">
        Our IT courses are led by experienced practitioners and built around real-world
        scenarios. All courses are delivered by Cotec UK.
      </p>
      {programmes.map((p) => (
        <article className="programme" key={p.title}>
          <h2>{p.title}</h2>
          <p>{p.intro}</p>
          {p.courses.length > 0 && (
            <ul className="service-list">
              {p.courses.map((c) => <li key={c}>{c}</li>)}
            </ul>
          )}
        </article>
      ))}
      <p className="section-cta">
        Not sure where to start? <Link to="/contact">Get in touch</Link>.
      </p>
    </section>
  );
}
