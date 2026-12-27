Feature: Run the autopilot from the dashboard

  Scenario: The autopilot goes on while the checks pass
    Given the autopilot is on
    When a step before the final review ends and its checks pass
    Then the next step starts and the approval is the autopilot's

  Scenario: A carousel that already waited goes on
    Given a carousel that waits for a person
    When the autopilot is turned on
    Then the next step starts

  Scenario: It always stops at the final review
    Given the autopilot is on
    When the final review is reached
    Then it waits for a person and nothing is published

  Scenario: The final review is refused to the autopilot everywhere
    Given a decision of the autopilot for a final review
    When it is asked for or was already queued
    Then it is refused

  Scenario: It stops when a check fails
    Given the autopilot is on
    When a step ends with a check that failed
    Then the carousel waits and shows the reason

  Scenario: A held step is not tried again
    Given the autopilot stopped at a step
    When the worker looks again
    Then nothing starts until a person did something

  Scenario: A step that came back waits for a person
    Given a step the autopilot approved
    When the same step waits again and nobody did anything
    Then the autopilot stops and says so

  Scenario: Changes in the editor are not skipped
    Given someone changed a slide in the editor and did not apply it
    When the pictures are ready and their checks pass
    Then the autopilot waits and says so until the change is applied or undone

  Scenario: An archived carousel is left alone
    Given a carousel with the autopilot on that was archived
    When the worker looks for waiting steps
    Then nothing starts

  Scenario: Switching it off
    Given a step is running with the autopilot on
    When it is switched off
    Then the step ends and the carousel waits

  Scenario: A step never starts twice
    Given two workers, or one that was restarted
    When both look at the same waiting step
    Then one approval is queued

  Scenario: Someone else was asked to review
    Given a carousel with a reviewer of its own
    When another person turned the autopilot on
    Then it stops and leaves the step to the reviewer

  Scenario: The owner's autopilot keeps its carousels
    Given a carousel made by the owner's autopilot
    When its switch is turned on
    Then that is refused and this autopilot never decides a step of it

  Scenario: The line of a company still counts
    Given a company with a step in line
    When the autopilot approves a step of another carousel of it
    Then that step waits in the same line

  Scenario: New carousels follow their studio
    Given a studio that turned the autopilot on for new carousels
    When a carousel is made there and in another studio
    Then only the first one starts with it on, and the daily limit counts both ways

  Scenario: A company added later has the autopilot
    Given a made-up company with no settings of its own
    When its user turns the autopilot on
    Then its carousel goes from the research to the final review

  Scenario: A carousel of another studio is refused
    Given a user of one company
    When they turn on the autopilot of another company's carousel
    Then that is refused
