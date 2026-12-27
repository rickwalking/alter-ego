Feature: Every slide looks finished
  A new carousel has a picture on every slide but the closing card, and every text on
  it can be read on a phone. A carousel made before is drawn as it was approved.

  Scenario: Every slide but the closing card gets its own picture
    Given a new carousel of any kind and length
    When its pictures are planned
    Then every slide but the closing card has a picture of its own

  Scenario: The first slide of a point of view keeps the owner's photo
    Given a new "Ponto de Vista" carousel
    When its pictures are planned
    Then the first slide shows the owner's photo and no picture is made for it

  Scenario: A picture is asked for in the shape of the slide
    Given a new carousel
    When a picture is asked for
    Then it is tall, and nothing in the request asks for a wide frame

  Scenario: A carousel made before asks for the same pictures
    Given a carousel made with an earlier contract
    When a picture is asked for
    Then the request is the one it was approved with

  Scenario: Every text can be read over any picture
    Given a new carousel with pictures that are all white or all black
    When its slides are drawn for the final files
    Then no text is smaller than 24 pixels
    And every text stands out from what is behind it

  Scenario: The title of a cover stays above the person
    Given a new "Ponto de Vista" carousel with the owner's photo
    When its title is as long as the rules allow
    Then the title, the text below it and their shade end in the top 28 percent of the slide
    And the rest of the photo has no shade, but behind the two small texts at the bottom

  Scenario: The colours of the deck stay
    Given a new carousel with a colour that is hard to read over a picture
    When its highlighted words and slide numbers are drawn
    Then they keep that colour, only as much lighter or darker as reading needs

  Scenario: The subject above the title is short or absent
    Given a new carousel
    When its subject is the whole topic or a long text
    Then the first slide shows no subject
    And the audience is never written on the slide

  Scenario: A carousel made before is drawn as before
    Given a carousel made with an earlier contract
    When it is drawn again
    Then nothing of the new look is on its page

  Scenario: A template that draws its own objects takes no picture
    Given a company whose template draws its own objects
    When a new carousel of it is planned
    Then no picture is made and its slides keep their drawing

  Scenario: A slide says that its picture is missing
    Given a slide whose picture was not made
    When a person opens the slides
    Then the slide says that it has no picture and offers a new try

  Scenario: The failure names the pictures that failed
    Given two pictures of a carousel were not made
    When a person opens the carousel
    Then the notice names the two slides and says that the others stay
