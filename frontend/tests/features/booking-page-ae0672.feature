# language: en
@AE-0672 @frontend @public
Feature: Service catalog and booking page
  A visitor picks a service, sees its published price and reaches the
  scheduler. The page works without JavaScript and without the backend.

  Scenario Outline: Published price
    Given a visitor reading in <language>
    When the booking page shows the <service>
    Then its price reads <price>
    Examples:
      | language   | service    | price                                     |
      | English    | assessment | $1,500 per assessment, fixed price        |
      | English    | sprint     | From $5,000 per sprint                    |
      | English    | fractional | From $3,000 per month, up to 20 hours     |
      | Portuguese | assessment | R$ 2.500 por avaliação, preço fixo        |
      | Portuguese | sprint     | A partir de R$ 8.000 por sprint           |
      | Portuguese | fractional | A partir de R$ 5.000 por mês, até 20 horas |

  Scenario: The partner service publishes no price
    When the booking page shows the agency partnership
    Then it says the rate is agreed per project

  Scenario: A link names a service
    Given a booking link with the sprint
    When it opens
    Then the sprint is selected

  Scenario: Changing the service
    Given the booking page with the sprint selected
    When the visitor picks the assessment
    Then the assessment is selected, with or without JavaScript

  Scenario: Unknown service
    Given a booking link with no service, or one that does not exist
    When it opens
    Then "Not sure yet" is selected

  Scenario: Service carried to the scheduler
    Given a visitor on the booking page with the sprint selected
    When they continue
    Then the scheduler link carries the sprint and no personal data

  Scenario: Scheduler link not configured
    Given no usable scheduler link is configured
    When the booking page opens
    Then LinkedIn is offered and no broken link is shown

  Scenario: The backend does not answer
    Given a backend that refuses connections or never replies
    When the booking page opens
    Then it shows every service and the way to book

  Scenario: Keyboard only
    Given a visitor who uses only the keyboard
    When they move through the booking page
    Then they can pick a service and reach the scheduler link with visible focus

  Scenario: Small and large screens
    When the booking page or a privacy page is 375, 768 or 1440 px wide
    Then it has no horizontal scrolling

  Scenario: Company deployment
    Given a deployment that serves a company profile
    When the booking page or the English privacy page is requested
    Then it is not served

  Scenario: The menu has a booking button
    When the public header is shown
    Then its button opens the booking page

  Scenario: The scheduler setting reaches production
    When a deploy writes the settings of the frontend container
    Then the scheduler link is one of them
