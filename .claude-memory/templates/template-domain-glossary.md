# Domain Glossary

> **Template for documenting business terms and service responsibilities.**
> Copy this file to `.claude/domain/domain-glossary.md` in your service and customize.

---

## Business Terms

### [Term Name]

**Definition**: [Clear, concise definition of the term]

**Context**: [When/where this term is used in the system]

**Examples**:
- [Example usage 1]
- [Example usage 2]

**Related Terms**: [Link to related concepts]

---

### [Another Term]

**Definition**: [Clear, concise definition]

**Context**: [Usage context]

**Aliases**: [Other names for this concept]

**Notes**: [Important caveats or edge cases]

---

## Service Responsibilities

### [Service Name]

**Primary Purpose**: [What this service does in one sentence]

**Owns**:
- [Data/Entity it owns]
- [Functionality it provides]

**Depends On**:
- [Other services it calls]
- [External APIs it uses]

**Used By**:
- [Services that depend on this one]
- [External consumers]

**Key Endpoints**:
- `GET /api/[resource]` - [Description]
- `POST /api/[resource]` - [Description]

---

## Key Workflows

### [Workflow Name]

**Description**: [What this business process accomplishes]

**Steps**:
1. [First step]
2. [Second step]
3. [Third step]

**Services Involved**:
- [Service 1]: [Role]
- [Service 2]: [Role]

**Edge Cases**:
- [Edge case 1]: [How it's handled]
- [Edge case 2]: [How it's handled]

---

### [Another Workflow]

**Description**: [Business process description]

**Trigger**: [What initiates this workflow]

**Outcome**: [What happens when complete]

**Failure Modes**: [What can go wrong and how it's handled]

---

## Domain Rules

### Business Rules

1. **[Rule Name]**: [Rule description]
   - Example: [When rule applies]
   - Exception: [If any]

2. **[Another Rule]**: [Rule description]
   - Rationale: [Why this rule exists]

### Validation Rules

1. **[Entity Validation]**: [What must be true]
   - Field: [Constraint]
   - Field: [Constraint]

---

## Data Models (Conceptual)

### [Entity Name]

**Represents**: [What this entity models in the real world]

**Key Attributes**:
- `[attribute]`: [Description and constraints]
- `[attribute]`: [Description and constraints]

**Relationships**:
- Has many [related entity]
- Belongs to [parent entity]

**Lifecycle**:
- Created when: [Trigger]
- Updated when: [Conditions]
- Deleted when: [Conditions]

---

## Common Acronyms

- **[ACRONYM]**: [Full expansion] - [Brief explanation]
- **[ACRONYM]**: [Full expansion] - [Brief explanation]

---

## External Integrations

### [External Service Name]

**Purpose**: [Why we integrate with this]

**Our Usage**: [How we use it]

**API Docs**: [Link to external docs]

**Auth Method**: [How we authenticate]

**Rate Limits**: [Any known limits]

---

## Glossary Index

Quick reference of all terms defined in this document:

- [Term A](#term-a)
- [Term B](#term-b)
- [Workflow C](#workflow-c)

---

**Last Updated**: [YYYY-MM-DD]
**Maintainer**: [Your Name/Team]

*Update this file when introducing new business concepts, workflows, or service responsibilities.*
