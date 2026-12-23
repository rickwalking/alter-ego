Feature: Isolated deployments

  Each business runs in its own deployment. The personal one keeps every feature; a
  company's holds nothing of it, and has no chat, blog, Scout, autopilot or channel.

  Scenario: Personal credential copied by mistake
    Given an insurance deployment with a personal channel setting
    When it starts
    Then startup fails and names the variable, not its value

  Scenario: Personal address or search index copied by mistake
    Given an insurance deployment with the personal site's address or the default index
    When it starts
    Then startup fails and names the variable

  Scenario: A clean insurance deployment
    Given an insurance deployment with its own settings only
    When it starts
    Then the isolation check passes

  Scenario: Personal features are off
    Given the insurance deployment
    When the chat, search, blog, Scout, autopilot or a webhook is requested
    Then the answer is not found

  Scenario: Every route has a decision
    Given the routes of the application
    When one is on neither the company's nor the personal list
    Then the test fails

  Scenario: Personal jobs do not run
    Given the insurance deployment
    When the background worker starts
    Then no channel, blog, boost or repost job is part of it

  Scenario: A refused deployment sends nothing out
    Given an insurance deployment with a personal setting
    When the web process or the generation worker starts
    Then it stops before logs, traces or prompts reach another service

  Scenario: The runbook's settings start
    Given a server set up with the runbook's environment file
    When the production compose file fills in what the runbook leaves out
    Then the isolation check of the web process and of the worker passes

  Scenario: A new server can store images
    Given an empty volume for the images
    When the backend image starts as its own user
    Then the folder of the images belongs to that user

  Scenario: Personal deployment is unchanged
    Given a deployment that serves pedro, or that names no profile
    When it starts
    Then its settings are accepted and every route and job is there

  Scenario: Foreign session
    Given a session signed by another deployment
    When it is used here
    Then the request is refused
