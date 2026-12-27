Feature: The link to a blog post looks right where it is shared
  As the owner of the site
  I want the preview of a shared post to show its picture and text
  So that people see what the post is about

  Scenario: The picture of a shared link has the public address
    Given a post with its own cover
    When its link is shared
    Then the address of the picture starts with the public address of the site

  Scenario: A post without a subtitle is described by its first sentences
    Given a post without a subtitle
    When its link is shared
    Then the description is the first sentences of the text, without markup

  Scenario: The preview has one language
    Given a post whose only title is Portuguese
    When a service that tells no language asks for its preview
    Then the description is Portuguese like the title

  Scenario: A post made from a carousel is not swiped
    Given a post made from a carousel
    When it is opened
    Then nothing tells the reader to swipe
