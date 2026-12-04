from bs4 import BeautifulSoup

def cleanup_html(raw_fetched:str) -> str:
    """
    Cleans up raw HTML content by removing unnecessary tags and formatting.
    :param raw_fetched: Raw HTML content fetched from a URL.
    :return: Cleaned text content.
    """

    # Parse the HTML content
    soup = BeautifulSoup(raw_fetched, 'html.parser')

    # Remove script and style elements
    for script_or_style in soup(['script', 'style']):
        script_or_style.decompose()

    # Get text and strip leading/trailing whitespace
    cleaned_text = soup.get_text().strip()

    # Replace multiple spaces with a single space
    cleaned_text = ' '.join(cleaned_text.split())

    return cleaned_text

if __name__ == "__main__":
    # Example usage
    raw_html = r"""\
                    <!-- Column 2 -->
            <div class="col-md-2">
                <div class="footer-header-ma">Degrees</div>
                <ul class="list-unstyled footer-links-ma">
                    <li><a href="/online-accounting-associate-degree">Accounting</a></li>
                    <li><a href="/online-business-management-associate-degree">Business Management</a></li>
                    <!--<li><a href="/online-entrepreneurship-associate-degree">Entrepreneurship</a></li>-->
                    <li><a href="/online-health-information-technology-associate-degree">Health Information Technology</a></li>
                    <li><a href="/online-human-resources-associate-degree">Human Resources</a></li>
                    <li><a href="/online-medical-assistant-associate-degree">Medical Assistants</a></li>
                    <li><a href="/online-medical-specialties-associate-degree">Medical Specialists</a></li>
                    <li><a href="/online-social-work-associate-degree">Social Work</a></li>
                </ul>
            </div>

            <!-- Column 3 -->
            <div class="col-md-2">
                <div class="footer-header-ma">High School</div>
                <ul class="list-unstyled footer-links-ma">
                    <li><a href="/online-high-school/program-options">All Program Options</a></li>
                    <li><a href="/online-high-school/adult-learners">For Adults</a></li>
                    <li><a href="/online-high-school/traditional-students">For Teens</a></li>
                    <li><a href="/online-high-school/homeschool-programs">Homeschool</a></li>
                    <li><a href="/online-high-school/career-pathway-programs">Career Pathways</a></li>
                </ul>
            </div>

            <!-- Column 4 -->
            <div class="col-md-2">
                <div class="footer-header-ma">Tuition & Financing</div>
                <ul class="list-unstyled footer-links-ma">
                    <li><a href="/tuition-and-financing">Tuition & Financing</a></li>
                    <li><a href="/tuition-and-financing/payment-options-and-affordable-tuition">Payment Options</a></li>
                    <li><a href="/tuition-and-financing/money-back-commitment">Money-Back Commitment</a></li>
                </ul>
            </div>

            <!-- Column 5 -->
            <div class="col-md-2">
                <div class="footer-header-ma">Student Life</div>
                <ul class="list-unstyled footer-links-ma">
                    <li><a href="/blog">USCI Blog</a></li>
                    <li><a href="/reviews">Reviews</a></li>
                    <li><a href="/student-services/bookstore">Bookstore</a></li>
                    <!--<li><a href="/library">Library</a></li>-->
                </ul>
            </div>

            <!-- Column 6 -->
            <div class="col-md-2">
                <div class="footer-header-ma">About USCI</div>
                <ul class="list-unstyled footer-links-ma">
                    <li><a href="/about-usci">About USCI</a></li>
                    <li><a href="/about-usci/mission">Mission and Guiding Principles</a></li>
                    <li><a href="/about-usci/faq">Common Questions</a></li>
                    <li><a href="#">Careers</a></li>
                </ul>
            </div>
        </div>
    </div>

    <hr>
    <!-- Second Section of Footer -->

    <div class="container">
        <div class="row">
            <!-- Office Location (Left) -->
            <div class="col-md-4">
                <div class="footer-office-location">
                    <p><span style="font-weight:bold">Office Location</span><br> 2001 Lowe Street<br>Fort Collins, CO 80525<br>1-866-250-6851</p>
                </div>
            </div>

            <!-- Logos Section (Right) -->
            <div class="col-md-8">
                <div class="row" id="footer-logos-mast">
                    <div class="col-6 col-md-4 text-center footer-accred-logos">
                        <!-- TrustBox widget - Mini -->
                        <div class="trustpilot-widget" data-locale="en-US" data-template-id="53aa8807dec7e10d38f59f32" data-businessunit-id="58b846e20000ff00059dabca" data-style-height="150px" data-style-width="100%">
                            <a href="https://www.trustpilot.com/review/www.uscareerinstitute.edu" target="_blank" rel="noopener">Trustpilot</a>
                        </div>
                        <!-- End TrustBox widget -->
                    </div>

                    <div class="col-6 col-md-4 text-center footer-accred-logos">
                        <a href="https://www.deac.org">
                            <picture>
                                <img src="/images/DEAC-Logo-USCI.webp" class="accredpt" alt="DEAC" title="DEAC Logo" loading="lazy">
                            </picture>
                        </a>
                    </div>

                    <div class="col-6 col-md-4 text-center footer-accred-logos" id="bbb-foot-logo">
                        <a href="https://www.bbb.org/us/co/fort-collins/profile/online-education/us-career-institute-0805-46071743">
                            <picture>
                                <source srcset="/images/bbb-logo-horizontal.webp" type="image/webp">
                                <source srcset="/images/bbb-logo-horizontal.jpg" type="image/jpeg">
                                <img src="/images/bbb-logo-horizontal.jpg" class="accredpt" alt="BBB" title="BBB Logo" loading="lazy">
                            </picture>
                        </a>
                    </div>
                </div>
            </div>
        </div>
    </div>
    <div class="container-fluid">
        <hr>
    </div>
    <div class="container">
        <div class="col-12 text-left">
            <p style="font-size:16px; font-weight:400; font-style:normal">© Copyright 2025 Weston Distance Learning, Inc. | <a href="/privacy-policy">Privacy Policy</a> | <a href="/about-usci/site-map">Site Map</a></p>
        </div>
    </div>
</footer>




<!-- START: COOKIE CONSENT -->
<div id="cookie_consent" style="z-index:1;">
    <div class="row">
        <div class="col-xs-12 col-sm-9">
            This website uses cookies to ensure you get the best experience on our website. If you use our website, that means you consent to the use of cookies.
            <a href="https://www.uscareerinstitute.edu/privacy-policy">Privacy Policy</a>
        </div>
        <div class="col-xs-12 col-sm-3">
            <span id="accept_cookies" class="btn">I accept</span>
        </div>
    </div>



</div>

<style type="text/css">
    #cookie_consent {
        width: 100%;
        padding: 20px;
        background: black;
        color: white;
        position: fixed !important;
        bottom: 0 !important;
        text-align: center;
        z-index: 1000!important;
    }
    #cookie_consent a {
        color: white;
        text-decoration: underline;
    }
    #accept_cookies {
        cursor: pointer;
        color: black;
        background-color: rgb(241, 214, 0);
        font-weight: bold;
    }
</style>

<!-- END: COOKIE CONSENT -->



<!-- BEGIN: Google Code for General Tag -->
<script type="text/javascript">
    /* <![CDATA[ */
    var google_conversion_id = 1016128938;
    var google_conversion_label = "SX35CMaj2QMQqsvD5AM";
    var google_custom_params = window.google_tag_params;
    var google_remarketing_only = true;
    /* ]]> */
</script>
<script type="text/javascript" src="//www.googleadservices.com/pagead/conversion.js">
</script>
<noscript>
    <div style="display:inline;">
        <img height="1" width="1" style="border-style:none;" alt=""
             src="//googleads.g.doubleclick.net/pagead/viewthroughconversion/1016128938/?value=0&amp;label=SX35CMaj2QMQqsvD5AM&amp;guid=ON&amp;script=0"/>
    </div>
</noscript>
<!-- END: Google Code for General Tag -->







<!-- END: Schema.org code -->

<!-- BEGIN: Marketo -->
<!--<script type="text/javascript">
(function() {
  var didInit = false;
  function initMunchkin() {
    if(didInit === false) {
      didInit = true;
      Munchkin.init('398-JJG-336');
    }
  }
  var s = document.createElement('script');
  s.type = 'text/javascript';
  s.async = true;
  s.src = '//munchkin.marketo.net/munchkin.js';
  s.onreadystatechange = function() {
    if (this.readyState == 'complete' || this.readyState == 'loaded') {
      initMunchkin();
    }
  };
  s.onload = initMunchkin;
  document.getElementsByTagName('head')[0].appendChild(s);
})();
</script>-->
<!-- END: Marketo -->

<script src="/js/all-bootstrap5.js?id=d6f764f6a7954eabce7fa8845f36dd89"></script>

<!-- Global site tag (gtag.js) - Google Analytics -->
<!--<script async src="https://www.googletagmanager.com/gtag/js?id=UA-23740097-3"></script> -->
<!--<script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){dataLayer.push(arguments);}
    gtag('js', new Date());

    gtag('config', 'UA-23740097-3', { });
</script> -->

<!--anti-flicker snippet (recommended)  -->
<!--<style>.async-hide { opacity: 0 !important} </style>-->
<!--<script>(function(a,s,y,n,c,h,i,d,e){s.className+=' '+y;h.start=1*new Date;
        h.end=i=function(){s.className=s.className.replace(RegExp(' ?'+y),'')};
        (a[n]=a[n]||[]).hide=h;setTimeout(function(){i();h.end=null},c);h.timeout=c;
    })(window,document.documentElement,'async-hide','dataLayer',4000,
        {'GTM-TPWTH5F':true});
</script>-->



<!-- TrustBox script -->

<!-- End Trustbox script -->

<script>
    $(document).ready(async function() {
        await loadScript("//widget.trustpilot.com/bootstrap/v5/tp.widget.bootstrap.min.js");
    });
</script>

<!--<script>
    const mq = window.matchMedia( "(min-width: 768px)" );
    if (mq.matches) {

        (function () {
            var s = document.createElement('script'),
                e = !document.body ? document.querySelector('head') : document.body;
            s.src = 'https://acsbapp.com/apps/app/dist/js/app.js';
            s.async = true;
            s.onload = function () {
                acsbJS.init({
                    statementLink: '',
                    footerHtml: '',
                    hideMobile: false,
                    hideTrigger: false,
                    language: 'en',
                    position: 'left',
                    leadColor: '#146FF8',
                    triggerColor: '#146FF8',
                    triggerRadius: '50%',
                    triggerPositionX: 'left',
                    triggerPositionY: 'bottom',
                    triggerIcon: 'people',
                    triggerSize: 'medium',
                    triggerOffsetX: 20,
                    triggerOffsetY: 20,
                    mobile: {
                        triggerSize: 'small',
                        triggerPositionX: 'right',
                        triggerPositionY: 'center',
                        triggerOffsetX: 0,
                        triggerOffsetY: 0,
                        triggerRadius: '50%'
                    }
                });
            };
            e.appendChild(s);
        }());
    }
</script>-->


    <script>
        (function(d){
        var s = d.createElement("script");
        /* uncomment the following line to override default position*/
        /* s.setAttribute("data-position", 3);*/
        /* uncomment the following line to override default size (values: small, large)*/
        /* s.setAttribute("data-size", "small");*/
        /* uncomment the following line to override default language (e.g., fr, de, es, he, nl, etc.)*/
        /* s.setAttribute("data-language", "language");*/
        /* uncomment the following line to override color set via widget (e.g., #053f67)*/
        /* s.setAttribute("data-color", "#053e67");*/
        /* uncomment the following line to override type set via widget (1=person, 2=chair, 3=eye, 4=text)*/
        /* s.setAttribute("data-type", "1");*/
        /* s.setAttribute("data-statement_text:", "Our Accessibility Statement");*/
        /* s.setAttribute("data-statement_url", "http://www.example.com/accessibility")";*/
        /* uncomment the following line to override support on mobile devices*/
        /* s.setAttribute("data-mobile", true);*/
        /* uncomment the following line to set custom trigger action for accessibility menu*/
        /* s.setAttribute("data-trigger", "triggerId")*/
        s.setAttribute("data-account", "I4LdBQ2acq");
        s.setAttribute("src", "https://cdn.userway.org/widget.js");
        (d.body || d.head).appendChild(s);
    })(document)
</script>





</body>
</html>
"""
    cleaned_text = cleanup_html(raw_html)
    print(cleaned_text)  # Output: "This is a test."

    print(f"initial raw HTML length: {len(raw_html)}")
    print(f"cleaned text length: {len(cleaned_text)}")
