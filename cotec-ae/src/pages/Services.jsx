export default function Services() {
  const items = ['Strategy and advisory', 'Business setup in the UAE', 'Operations support', 'Market entry'];
  return (
    <section className="container section">
      <h1>Services</h1>
      <p>[Placeholder: service list to be confirmed against cotec.uk.]</p>
      <ul className="service-list">
        {items.map((i) => <li key={i}>{i}</li>)}
      </ul>
    </section>
  );
}
