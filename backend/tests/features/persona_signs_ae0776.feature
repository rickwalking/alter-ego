Feature: A carousel is signed by the persona it is written as

  Scenario: The last slide shows the persona and nothing of the studio
    Given two personas in one studio, each with a public identity
    When a carousel is made with each of them
    Then the last slide has that persona's name, handle, site, photo and sentence
    And nothing of the owner of the studio, in Portuguese and in English

  Scenario: What a persona does not have is left out and said in the editor
    Given a persona without a public identity
    When a carousel is made with it
    Then its slides show no name, handle, site or photo
    And the editor says that the name and the handle are missing, without holding the slide

  Scenario: The studio's own persona signs as before
    Given the persona the studio is named after, without a public identity
    Then its carousels show what they always showed

  Scenario: The studio's own persona changes only what it filled in
    Given that persona with another handle
    Then the handle is the new one and the rest is the studio's

  Scenario: A carousel that exists does not change by itself
    Given a carousel made with a persona
    When the persona is changed
    Then the carousel is signed as before

  Scenario: The signature of one carousel is changed in the editor
    When a person writes another name and handle and chooses a photo for the last slide
    Then the drawing and the final page show them
    And a sentence nobody wrote names the new handle

  Scenario: A sentence a person wrote stays
    Given a last slide with a sentence of its own
    When its handle is changed
    Then the sentence stays as written

  Scenario: The sentence follows a handle that is still being typed
    Given a page that sends the sentence with an earlier handle
    Then the sentence names the handle of the signature

  Scenario: A photo that is gone or needs a credit is refused as a signature

  Scenario: The caption, the post and the article are signed by the persona
    Given a carousel of a persona
    Then its texts end with the name, handle and site of the persona
    And the post is not written after the owner's own posts

  Scenario: The texts follow a signature changed in the editor
    Given a caption, posts and an article signed by the persona
    When a person changes the signature on the last slide
    Then their signature line changes with it
    And a line that a person rewrote or took out stays that way

  Scenario: The persona page stores how it signs
    When a person sends a name, a handle and a photo
    Then they are kept, with the photo made small and square

  Scenario: A photo that is no picture is refused

  Scenario: Final review does not wait for a photo the persona does not have
