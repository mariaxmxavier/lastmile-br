---
type: OpenSpec Spec Delta
title: courier-assistant spec
description: AI assistant chat.
resource: /openspec/changes/frontend-courier-mockup/specs/courier-assistant/spec.md
timestamp: 2026-12-10T00:00:00Z
---

# Spec Delta

## Purpose

Lets couriers ask for help in free text and get answers and next actions, replacing scripted support shortcuts.

## ADDED Requirements

### Requirement: Free-text chat
Assistente SHALL let the courier send a text message and SHALL show the assistant's reply from the assistant contract, keeping the conversation in order.

#### Scenario: Ask a question
- **WHEN** the courier sends "Cliente não atende"
- **THEN** the message appears, a typing indicator shows, and then the reply appears below it

### Requirement: Quick replies
When a reply carries quick replies, the app SHALL render them as tappable chips, and tapping one SHALL send its text as the next message.

#### Scenario: Tap quick reply
- **WHEN** the courier taps the quick reply "Já toquei em Cheguei"
- **THEN** that text is sent as a message

### Requirement: Conversation continuity
The app SHALL send the `conversationId` returned by the first reply on every later message in the same session.

#### Scenario: Second message
- **WHEN** the courier sends a second message
- **THEN** the request includes the conversationId from the first reply

### Requirement: Failure state
If a message fails to send, the app SHALL keep the text and offer "Tentar de novo".

#### Scenario: Network error
- **WHEN** the send request fails
- **THEN** the message is marked unsent and shows a "Tentar de novo" action
