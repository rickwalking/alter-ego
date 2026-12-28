Feature: Find a photo of a real person or place in the editor
  A person looks for a name, sees who took each photo, and puts one on the slide.

  Scenario: A photo of a real person goes on the slide
    When a person looks for a name and takes a photo
    Then only that slide gets it, with its author
    And one undo takes both away

  Scenario: The rights of the person on the photo in a company
    Given a carousel of a company
    Then no photo can be taken before the person says that they understood

  Scenario: Nothing is found
    When no free photo is found
    Then the page says so and names another way

  Scenario: The library does not answer
    When the library is busy
    Then the page says so and can ask again

  Scenario: Another picture after a photo of others
    Given a slide with a photo of others
    When a person puts their own picture there
    Then the author is gone

  Scenario: The look on all slides with a photo of others
    Given a slide with a photo of others
    When its look goes on all slides
    Then no other slide names the author
