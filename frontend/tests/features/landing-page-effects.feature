# Landing page CSS effects and responsive layout
# Ticket: AE-0003
# Plan: docs/plans/landing-page-css-effects-responsive.md

Feature: Landing page CSS effects and responsive layout

  Scenario: Homepage hero stacks on mobile with the headline first
    Given the viewport width is 375
    When I open "/"
    Then the hero heading appears above the illustrative workflow

  Scenario: Primary CTA has hover lift on desktop
    Given the viewport width is 1280
    When I open "/"
    And I hover the "Book a call" button
    Then the primary CTA has a negative translateY transform

  Scenario: Reduced motion disables hover transform
    Given reduced motion is preferred
    When I open "/"
    And I hover the "Book a call" button
    Then the primary CTA transform is none

  Scenario: The agencies card lifts on hover
    Given the viewport width is 1280
    When I open "/"
    And I scroll to the services section
    And I hover the card for agencies
    Then that card has a negative translateY transform
