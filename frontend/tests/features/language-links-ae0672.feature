# language: en
@AE-0672 @frontend @public
Feature: Links that choose the interface language
  A shared link can open the homepage, the partner page or the booking page in
  one language. Elsewhere the parameter keeps choosing the content language.

  Scenario: The link wins over the cookie and the browser
    Given a visitor whose cookie or browser asks for Portuguese
    When they open the homepage or the booking page with lang=en
    Then the page is in English

  Scenario: The choice is remembered
    Given a visitor who opened the booking page with lang=pt
    When they open another page without lang
    Then it is in Portuguese

  Scenario: Invalid language
    When the booking page opens with a language the site does not have
    Then the parameter is ignored and nothing is remembered

  Scenario: Switching language after a shared link
    Given a booking page opened with lang=en and a service
    When the visitor switches to Portuguese
    Then the page is shown in Portuguese with the same service
    And the address no longer has lang

  Scenario: Content pages keep their own parameter
    When a blog post or a carousel opens with lang
    Then the interface language does not change
    And the language switcher leaves the parameter in the address
