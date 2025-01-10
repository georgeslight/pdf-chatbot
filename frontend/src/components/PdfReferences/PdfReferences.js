import React, { useState, useEffect } from "react";
import "./PdfReferences.css";

function PdfReferences() {
    const [isLeftPopupVisible, setLeftPopupVisible] = useState(false);
    const [fileNames, setFileNames] = useState([]);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState(null);

    const toggleLeftPopup = () => {
        setLeftPopupVisible(!isLeftPopupVisible);

        if (!isLeftPopupVisible) {
            fetchFileNames(); // Fetch file names when opening the popup
        }
    };

    const fetchFileNames = async () => {
        setLoading(true);
        setError(null);

        try {
            const response = await fetch(`${process.env.REACT_APP_BACKEND_URL}/list-documents`);
            if (!response.ok) {
                throw new Error("Failed to fetch file names");
            }
            const data = await response.json();
            setFileNames(data);
        } catch (err) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="pdf-references-container">
            <button className="long-button" onClick={toggleLeftPopup}>
                Browse references
            </button>
            {isLeftPopupVisible && (
                <div className="left-popup">
                    <h3>Uploaded PDFs</h3>
                    {loading ? (
                        <p>Loading...</p>
                    ) : error ? (
                        <p>Error: {error}</p>
                    ) : fileNames.length > 0 ? (
                        <ul className="file-list">
                            {fileNames.map((fileName, index) => (
                                <li key={index} className="file-item">
                                    <h4>{fileName}</h4>
                                </li>
                            ))}
                        </ul>
                    ) : (
                        <p>No files found.</p>
                    )}
                    <button className="close-popup" onClick={toggleLeftPopup}>
                        Schließen
                    </button>
                </div>
            )}
        </div>
    );
}

export default PdfReferences;
