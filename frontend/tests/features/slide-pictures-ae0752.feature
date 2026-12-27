Feature: Choose another picture for a slide in the editor
  A person finds a picture that exists already, or sends one, without leaving the slide.

  Scenario: A picture of this carousel
    Given a slide with a picture
    When a person opens "Change the picture" and chooses another one
    Then only that slide gets it, and one undo takes it away
    And the picture is seen whole again, with the filter it had

  Scenario: Pictures of other carousels
    When a person looks in other carousels
    Then they come with the title of their carousel, and more on request

  Scenario: A picture from the computer
    When a person sends a picture
    Then the slide gets it
    And a file that cannot be used is explained while the slide stays as it was

  Scenario: Back to the original picture
    Given a slide with a chosen picture
    When a person asks for the original one
    Then the slide has its own picture and keeps the filter

  Scenario: No place for a picture
    Given a slide that shows no picture, or pictures that are still being made
    Then no other picture is offered

  Scenario: The pictures cannot be read
    When the list does not come
    Then the page says so and can ask again

  Scenario: The look on all slides
    Given two slides with pictures of their own
    When the look of one is used on all
    Then each keeps its own picture
