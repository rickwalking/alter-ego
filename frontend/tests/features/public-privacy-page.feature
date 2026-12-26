Feature: Public privacy policy pages
  As a visitor, or Meta reviewing the site's ads app
  I want a public privacy policy at /privacidade and in English at /privacy
  So that the site states which data it uses and how to ask about it

  Scenario: The privacy policy is public
    Given an anonymous visitor
    When they open /privacidade or /privacy
    Then the page renders without a login redirect
    And the sitemap lists /privacidade

  Scenario: The privacy policy renders in Portuguese for every visitor
    Given a visitor with the site in Portuguese or in English
    When they open /privacidade
    Then the policy is shown in Portuguese, server-rendered, with its five sections

  Scenario: The English privacy policy renders in English for every visitor
    Given a visitor with the site in Portuguese or in English
    When they open /privacy
    Then the policy is shown in English, server-rendered, with its five sections

  Scenario: The policy describes booking
    When a visitor reads either privacy policy
    Then it says which data a booking uses
    And it names Cal.com as the scheduler and links its privacy policy

  Scenario: The policy says that the site asks for open times
    When a visitor reads either privacy policy
    Then it says the site asks Cal.com for open times and sends nothing about the visitor
    And it says the link carries the service, the time picked in the chat and no personal data

  Scenario: The policy says where the call happens and where the booking goes
    When a visitor reads either privacy policy
    Then it says the call takes place on Cal.com's video service
    And it says the booking is also copied to Google Calendar

  Scenario: The only contact is the LinkedIn profile
    When a visitor reads the privacy policy
    Then the only contact offered is the LinkedIn profile
    And the page has no email address, CNPJ or postal address

  Scenario: The marketing footer links the privacy policy
    Given a page with the marketing footer
    When the visitor reaches the footer
    Then the privacy link next to the copyright opens the policy in the language of the page

  Scenario: The footer is marked with the language it is written in
    Given a visitor with the site in Portuguese
    When they open /privacy
    Then the footer is marked as English, so that a screen reader says it in English
