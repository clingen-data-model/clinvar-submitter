(ns clinvar-submitter.env)

(def default-port 3000)

(defn parse-int [s]
  (Integer. (re-find #"\d+" s)))

(def port-num (if-let [p (System/getenv "CLINVAR_SUBMITTER_PORT")]
                (parse-int p)
                default-port))

;; Google Cloud Function URL
;; "https://us-central1-clingen-dx.cloudfunctions.net/ClinVarSCV"
(def scv-service-url (System/getenv "SCV_SERVICE_URL"))

;; The function requires an ID token whose audience is its URL.
(def scv-service-audience (or (System/getenv "SCV_SERVICE_AUDIENCE") scv-service-url))
                       
(def environment {:port-num port-num
                  :scv-service-url scv-service-url})


