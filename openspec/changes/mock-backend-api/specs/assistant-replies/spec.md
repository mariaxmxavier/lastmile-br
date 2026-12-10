---
type: OpenSpec Spec Delta
title: assistant-replies spec
description: Rule-based assistant replies and conversation persistence.
resource: /openspec/changes/mock-backend-api/specs/assistant-replies/spec.md
timestamp: 2026-12-10T00:00:00Z
---

# Spec Delta

## Purpose

Gives the simulated assistant deterministic, useful replies to common courier problems without a language model.

## ADDED Requirements

### Requirement: Keyword intents
The assistant SHALL match the message text (case- and accent-insensitive) against at least 5 intents: cliente não atende, endereço não encontrado, loja atrasada, ganhos/pagamento, and Score/Fidelidade. Each intent has a pt-BR reply and quick replies.

#### Scenario: Customer not answering
- **WHEN** the courier sends "cliente nao atende"
- **THEN** the reply tells them to tap "Cheguei" and wait 5 minutes, with quick replies including "Já toquei em Cheguei"

### Requirement: Fallback reply
If no intent matches, the assistant SHALL reply with a short help message listing the topics it covers.

#### Scenario: Unknown text
- **WHEN** the courier sends "bom dia"
- **THEN** the reply lists the supported topics as quick replies

### Requirement: Conversation persistence
The first message SHALL create a conversation document and return its id. Later messages with that id SHALL append both the courier's message and the reply to it.

#### Scenario: Two turns
- **WHEN** two messages are sent with the returned conversationId
- **THEN** the document holds 4 messages in order
