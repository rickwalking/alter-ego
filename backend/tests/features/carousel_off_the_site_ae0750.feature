Feature: A published carousel can be taken off the site
  The carousel itself stays, and so does what was made from it.

  Scenario: Off the site nobody finds the carousel
    Given a carousel on the site
    When its owner takes it off
    Then the public list does not show it
    And its public page answers not found

  Scenario: Taking it off changes nothing else
    Given a carousel on the site
    When its owner takes it off
    Then its texts, files, approval and version are as before

  Scenario: Published again it is back at the same address
    Given a carousel that was taken off the site
    When its owner publishes it again
    Then its public page answers at the same address

  Scenario: A scheduled Instagram post still goes out
    Given a carousel that was taken off the site
    When Instagram asks for the pictures of its scheduled post
    Then it gets them and the carousel may be posted
    And posting does not put the carousel back on the site

  Scenario: Its blog post stays online
    Given a carousel on the site with a published blog post
    When its owner takes the carousel off
    Then anybody can still read the blog post

  Scenario: A second request changes nothing
    Given a carousel that was taken off the site
    When its owner takes it off again
    Then the answer is the same and nobody lost anything

  Scenario: A carousel that was never published keeps everything private
    Given an approved carousel that was never on the site
    When its owner asks to take it off
    Then its pictures and its blog post are still private

  Scenario: Somebody else cannot take it off
    Given a carousel on the site
    When a person who may not open it asks to take it off
    Then the request is refused and the carousel stays on the site
