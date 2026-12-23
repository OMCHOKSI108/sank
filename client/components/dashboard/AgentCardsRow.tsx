const AGENT_CARDS = [
  { title: 'Release Radar', desc: 'Surfaces launch blockers before they slip.', color: '#F0B088' },
  { title: 'Safety Sentinel', desc: 'Tracks moderation readiness across surfaces.', color: '#F4A3A3' },
  { title: 'Plan Auditor', desc: 'Checks entitlement consistency across plans.', color: '#C97B7B' },
  { title: 'Growth Planner', desc: 'Organizes user acquisition experiments.', color: '#B8C97B' },
];

export default function AgentCardsRow() {
  return (
    <div className="dash-cards-row">
      {AGENT_CARDS.map((card) => (
        <div key={card.title} className="dash-card">
          <div className="dash-card-avatar" style={{ background: card.color }} />
          <div className="dash-card-title">{card.title}</div>
          <div className="dash-card-desc">{card.desc}</div>
        </div>
      ))}
    </div>
  );
}
